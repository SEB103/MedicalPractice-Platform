#!/bin/sh
# Test of backup.sh in a throw-away PostgreSQL container (CI, or locally with Docker):
#   sh deployment/backup/test-backup.sh
# A failed backup must never look like a successful one. No real data, no Compose stack needed.
set -eu
export MSYS_NO_PATHCONV=1 # Git Bash on Windows: leave container paths alone
cd "$(dirname "$0")"
IMAGE="$(sed -n 's/^ *image: \(postgres:.*\)$/\1/p' ../compose.prod.yml | head -n 1)"
NAME="medicalpractice-backup-test-$$"

fail() { echo "FAIL: $1" >&2; exit 1; }
box() { docker exec "$NAME" sh -c "$1"; }
trap 'docker rm -f -v "$NAME" >/dev/null 2>&1 || true' EXIT

# --init: PostgreSQL as process 1 would inherit what `timeout` kills below, take it for a crashed
# server process and restart in the middle of the test.
docker run -d --init --name "$NAME" -e POSTGRES_USER=practice -e POSTGRES_DB=practice \
    -e POSTGRES_PASSWORD=throw-away -e POSTGRES_HOST=127.0.0.1 "$IMAGE" >/dev/null
docker cp . "$NAME:/scripts" >/dev/null
for _ in $(seq 1 60); do
    box 'pg_isready -q -h 127.0.0.1 -U practice -d practice' && break
    sleep 1
done
box 'mkdir -p /backups /srv/media && echo fictional > /srv/media/file.txt'
box 'psql -q -h /var/run/postgresql -U practice -d practice -c "CREATE TABLE fictional AS SELECT 1 AS id"'

echo "1. Unreachable database: reported, retried, nothing kept"
log="$(box 'POSTGRES_HOST=invalid.invalid BACKUP_AT=00:00 BACKUP_CHECK_SECONDS=1 timeout 8 sh /scripts/backup.sh 2>&1 || true')"
[ "$(echo "$log" | grep -c 'backup FAILED')" -ge 2 ] || fail "failure not reported or not retried: $log"
echo "$log" | grep -q 'written' && fail "a failed backup was reported as written"
box '[ ! -e /backups/.last ]' || fail "a failed backup counts as done for today"
box '[ -z "$(find /backups -name "database.dump*")" ]' || fail "a failed backup left a dump behind"
box 'grep -q "\"last_success\": null, \"last_error\": \"20" /backups/status.json' || fail "status.json after a failure"

echo "2. Old copies survive as long as the new one fails"
box 'mkdir /backups/2001-01-01 && touch -d "60 days ago" /backups/2001-01-01'
box 'POSTGRES_HOST=invalid.invalid sh /scripts/backup.sh once 2>/dev/null' && fail "exit code of a failed backup is 0"
box '[ -d /backups/2001-01-01 ]' || fail "old backup removed although the new one failed"

echo "3. Normal backup: written once, status updated, old copy removed, restorable"
log="$(box 'BACKUP_AT=00:00 BACKUP_CHECK_SECONDS=1 timeout 6 sh /scripts/backup.sh 2>&1 || true')"
[ "$(echo "$log" | grep -c 'written')" -eq 1 ] || fail "expected exactly one backup: $log"
box 'grep -q "\"last_success\": \"20" /backups/status.json' || fail "status.json after a success"
box '[ ! -d /backups/2001-01-01 ]' || fail "expired backup was kept"
box 'sh /scripts/restore.sh "/backups/$(date +%F)" restore_check' >/dev/null || fail "restore failed"
box '[ "$(psql -At -h /var/run/postgresql -U practice -d restore_check -c "SELECT count(*) FROM fictional")" = 1 ]' || fail "restored data"

echo "4. Missing media: the good copy of the same day stays intact"
box 'mv /srv/media /srv/away; sh /scripts/backup.sh once 2>/dev/null' && fail "missing media not noticed"
box 'cd "/backups/$(date +%F)" && sha256sum -c --quiet SHA256SUMS' || fail "good copy damaged by a failed one"
box 'grep -q "\"last_success\": \"20.*\"last_error\": \"20" /backups/status.json' || fail "last success forgotten after an error"
box '[ -z "$(find /backups -name "*.part")" ]' || fail "partial files left behind"
echo "backup test passed"
