#!/bin/sh
# Nightly backup (container "backup", postgres image): database dump and media archive into
# /backups/YYYY-MM-DD/; folders older than BACKUP_KEEP_DAYS are removed.
#   backup.sh        run forever, once a day after BACKUP_AT (local time, TZ)
#   backup.sh once   run one backup now
# Encryption and a copy outside the server are set up for staging (deployment/README.md).
set -eu
KEEP_DAYS="${BACKUP_KEEP_DAYS:-14}"
AT="${BACKUP_AT:-02:30}"
export PGPASSWORD="$POSTGRES_PASSWORD"

backup_now() {
    day="$(date +%F)"
    dir="/backups/$day"
    mkdir -p "$dir"
    pg_dump -h "${POSTGRES_HOST:-postgres}" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f "$dir/database.dump.part"
    mv "$dir/database.dump.part" "$dir/database.dump"
    tar -C /srv -czf "$dir/media.tar.gz.part" media
    mv "$dir/media.tar.gz.part" "$dir/media.tar.gz"
    (cd "$dir" && sha256sum database.dump media.tar.gz > SHA256SUMS)
    # Only dated backup folders directly below /backups are removed.
    find /backups -mindepth 1 -maxdepth 1 -type d -name '20??-??-??' -mtime +"$KEEP_DAYS" -exec rm -r -- {} +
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
            if backup_now; then echo "$today" > /backups/.last; else echo "backup FAILED" >&2; fi
        fi
    fi
    sleep 600
done
