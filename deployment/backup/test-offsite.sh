#!/bin/sh
# Test of offsite.sh in a throw-away restic container with a local repository (CI, or locally with
# Docker):   sh deployment/backup/test-offsite.sh
# Fictional data only; no storage provider is contacted.
set -eu
export MSYS_NO_PATHCONV=1 # Git Bash on Windows: leave container paths alone
cd "$(dirname "$0")"
IMAGE="$(sed -n 's/^ *image: \(restic\/restic:.*\)$/\1/p' ../compose.prod.yml)"
NAME="medicalpractice-offsite-test-$$"

fail() { echo "FAIL: $1" >&2; exit 1; }
box() { docker exec "$NAME" sh -c "$1"; }
trap 'docker rm -f -v "$NAME" >/dev/null 2>&1 || true' EXIT

docker run -d --name "$NAME" --network none -e RESTIC_REPOSITORY=/repo -e RESTIC_PASSWORD=throw-away \
    --entrypoint sleep "$IMAGE" 900 >/dev/null
docker cp . "$NAME:/scripts" >/dev/null
box 'cat > /make.sh <<"END"
mkdir -p "/backups/$1" && cd "/backups/$1"
echo "Erika Musterfrau $1" > database.dump
echo "fictional media" > media.tar.gz
sha256sum database.dump media.tar.gz > SHA256SUMS
END'

echo "1. Repository not created yet: reported and retried; no password: refused"
box 'sh /make.sh 2027-01-10'
log="$(box 'OFFSITE_CHECK_SECONDS=1 timeout 12 sh /scripts/offsite.sh 2>&1 || true')"
[ "$(echo "$log" | grep -c 'offsite copy FAILED')" -ge 2 ] || fail "failure not reported or not retried: $log"
box 'grep -q "\"last_success\": null, \"last_error\": \"20" /backups/offsite/status.json' || fail "status after a failure"
box '[ ! -e /backups/offsite/.last ]' || fail "a failed copy counts as done"
box 'RESTIC_PASSWORD= sh /scripts/offsite.sh once 2>/dev/null' && fail "works without a password"

echo "2. Every backup is copied exactly once"
box 'sh /scripts/offsite.sh init' >/dev/null || fail "init"
log="$(box 'OFFSITE_CHECK_SECONDS=1 timeout 20 sh /scripts/offsite.sh 2>&1 || true')"
[ "$(echo "$log" | grep -c 'copy of 2027-01-10 written')" -eq 1 ] || fail "expected exactly one copy: $log"
box 'grep -q "\"last_success\": \"20" /backups/offsite/status.json' || fail "status after a success"
box '[ "$(stat -c %a /backups/offsite/status.json)" = 644 ]' || fail "the scheduler cannot read the status"

echo "3. Encrypted: nothing readable in the storage, wrong password refused"
box 'grep -rq "Musterfrau\|database.dump" /repo' && fail "readable data in the repository"
box 'RESTIC_PASSWORD=wrong sh /scripts/offsite.sh list >/dev/null 2>&1' && fail "readable with a wrong password"

echo "4. Restore: same files, checksums match"
box 'sh /scripts/offsite.sh restore' >/dev/null || fail "restore"
box 'cd /backups/offsite/restored/backups/2027-01-10 && sha256sum -c SHA256SUMS >/dev/null && grep -q Musterfrau database.dump' \
    || fail "restored data differs"

echo "5. A damaged backup is not copied"
box 'sh /make.sh 2027-01-11 && echo damaged >> /backups/2027-01-11/database.dump'
box 'sh /scripts/offsite.sh once >/dev/null 2>&1' && fail "damaged backup copied"
box 'grep -q "\"last_success\": \"20.*\"last_error\": \"20" /backups/offsite/status.json' || fail "last success forgotten"

echo "6. Expired copies are removed although every backup has its own folder"
box 'rm -r /backups/2027-01-11
for n in $(seq 1 20); do
    day="$(date -d "@$(($(date +%s) - n * 86400))" +%F)"
    sh /make.sh "$day"
    restic backup --quiet --host medicalpractice --tag nightly --time "$day 03:00:00" "/backups/$day"
    rm -r "/backups/$day"
done
sh /scripts/offsite.sh once' >/dev/null || fail "copy with older copies"
count="$(box 'restic snapshots --json | jq length')"
[ "$count" -ge 14 ] && [ "$count" -le 19 ] || fail "expected 14 daily and a few weekly/monthly copies, got $count"
box 'sh /scripts/offsite.sh check' >/dev/null || fail "repository check"
echo "offsite test passed ($count of 22 copies kept)"
