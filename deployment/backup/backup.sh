#!/bin/sh
# Nightly backup (container "backup", postgres image): database dump and media archive into
# /backups/YYYY-MM-DD/; folders older than BACKUP_KEEP_DAYS are removed after a successful backup.
#   backup.sh        run forever, once a day after BACKUP_AT (local time, TZ); a failed backup is
#                    tried again after BACKUP_CHECK_SECONDS
#   backup.sh once   run one backup now; exit code 0 only if it was written and is readable
# /backups/status.json holds the UTC time of the last success and of the last error.
# Encryption and a copy outside the server are set up for staging (deployment/README.md).
set -eu
KEEP_DAYS="${BACKUP_KEEP_DAYS:-14}"
AT="${BACKUP_AT:-02:30}"
CHECK_SECONDS="${BACKUP_CHECK_SECONDS:-600}"
STATUS=/backups/status.json
export PGPASSWORD="$POSTGRES_PASSWORD"

# set_status last_success|last_error: set this time to now and keep the other one.
set_status() {
    success="$(sed -n 's/.*"last_success": \("[^"]*"\).*/\1/p' "$STATUS" 2>/dev/null || true)"
    error="$(sed -n 's/.*"last_error": \("[^"]*"\).*/\1/p' "$STATUS" 2>/dev/null || true)"
    now="\"$(date -u +%FT%TZ)\""
    if [ "$1" = last_success ]; then success="$now"; else error="$now"; fi
    printf '{"last_success": %s, "last_error": %s}\n' "${success:-null}" "${error:-null}" > "$STATUS.part"
    mv "$STATUS.part" "$STATUS"
}

# Relies on "set -e", which the shell ignores inside a condition ("if backup_now", "backup_now ||").
# So it only runs in a process of its own ("backup.sh once").
backup_now() {
    day="$(date +%F)"
    dir="/backups/$day"
    mkdir -p "$dir"
    trap 'rm -f "$dir/database.dump.part" "$dir/media.tar.gz.part"; set_status last_error' EXIT
    pg_dump -h "${POSTGRES_HOST:-postgres}" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f "$dir/database.dump.part"
    test -s "$dir/database.dump.part"
    pg_restore --list "$dir/database.dump.part" > /dev/null
    tar -C /srv -czf "$dir/media.tar.gz.part" media
    # Both parts are complete: only now replace an earlier backup of the same day.
    mv "$dir/database.dump.part" "$dir/database.dump"
    mv "$dir/media.tar.gz.part" "$dir/media.tar.gz"
    (cd "$dir" && sha256sum database.dump media.tar.gz > SHA256SUMS)
    # Only dated backup folders directly below /backups are removed.
    find /backups -mindepth 1 -maxdepth 1 -type d -name '20??-??-??' -mtime +"$KEEP_DAYS" -exec rm -r -- {} +
    set_status last_success
    trap - EXIT
    echo "backup $day written"
}

if [ "${1:-}" = "once" ]; then
    backup_now
    exit 0
fi

echo "backup scheduler started (daily after $AT, keep $KEEP_DAYS days)"
while true; do
    today="$(date +%F)"
    now="$(date +%H:%M)"
    if [ "$now" = "$AT" ] || [ "$now" \> "$AT" ]; then
        if [ "$(cat /backups/.last 2>/dev/null || true)" != "$today" ]; then
            if sh "$0" once; then
                echo "$today" > /backups/.last
            else
                echo "backup FAILED - next attempt in $CHECK_SECONDS seconds" >&2
            fi
        fi
    fi
    sleep "$CHECK_SECONDS"
done
