#!/bin/sh
# Encrypted copy of the nightly backups outside the server (container "offsite", restic image,
# ADR 0007). Settings: RESTIC_REPOSITORY, RESTIC_PASSWORD and the access data of the storage.
#   offsite.sh           run forever: copy every new backup once; a failed copy is tried again
#   offsite.sh init      create the repository (once, by hand)
#   offsite.sh once      copy the newest backup now and remove expired copies
#   offsite.sh check     verify the repository including a sample of the stored data
#   offsite.sh list      show the stored copies
#   offsite.sh restore [snapshot]   write a copy (default: the newest) to /backups/offsite/restored
# /backups/offsite/status.json holds the UTC time of the last success and of the last error.
set -eu
CHECK_SECONDS="${OFFSITE_CHECK_SECONDS:-600}"
STATE=/backups/offsite
STATUS="$STATE/status.json"
# Fixed host and tag: every backup lies in another folder, and restic would otherwise treat each
# folder as a series of its own and never remove anything.
HOST=medicalpractice
TAG=nightly

: "${RESTIC_REPOSITORY:?set RESTIC_REPOSITORY}" "${RESTIC_PASSWORD:?set RESTIC_PASSWORD}"
# An unset region or key must not reach restic as an empty value.
for name in AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_DEFAULT_REGION; do
    eval "[ -n \"\${$name:-}\" ]" || unset "$name"
done
umask 077

# The status contains no personal data and is read by the scheduler (another user).
set_status() {
    success="$(sed -n 's/.*"last_success": \("[^"]*"\).*/\1/p' "$STATUS" 2>/dev/null || true)"
    error="$(sed -n 's/.*"last_error": \("[^"]*"\).*/\1/p' "$STATUS" 2>/dev/null || true)"
    now="\"$(date -u +%FT%TZ)\""
    if [ "$1" = last_success ]; then success="$now"; else error="$now"; fi
    printf '{"last_success": %s, "last_error": %s}\n' "${success:-null}" "${error:-null}" > "$STATUS.part"
    chmod 644 "$STATUS.part"
    mv "$STATUS.part" "$STATUS"
}

# Newest complete backup: SHA256SUMS is written last.
newest() {
    for file in /backups/20??-??-??/SHA256SUMS; do
        [ -e "$file" ] && dirname "$file"
    done | sort | tail -n 1
}

# As in backup.sh, "set -e" only works in a process of its own ("offsite.sh once").
copy_now() {
    trap 'set_status last_error' EXIT
    dir="$(newest)"
    [ -n "$dir" ] || { echo "no backup to copy yet" >&2; exit 1; }
    (cd "$dir" && sha256sum -c SHA256SUMS > /dev/null)
    restic unlock --quiet # removes only locks of processes that no longer run
    restic backup --quiet --retry-lock 5m --host "$HOST" --tag "$TAG" "$dir"
    restic forget --quiet --retry-lock 5m --host "$HOST" --tag "$TAG" --group-by host,tags \
        --keep-daily 14 --keep-weekly 8 --keep-monthly 6 --prune
    restic check --quiet --retry-lock 5m
    basename "$dir" > "$STATE/.last"
    set_status last_success
    trap - EXIT
    echo "offsite copy of $(basename "$dir") written"
}

mkdir -p "$STATE"
chmod 755 "$STATE"
case "${1:-}" in
    init) exec restic init ;;
    once) copy_now; exit 0 ;;
    check) exec restic check --read-data-subset=10% ;;
    list) exec restic snapshots --host "$HOST" --tag "$TAG" ;;
    restore)
        restic restore "${2:-latest}" --host "$HOST" --tag "$TAG" --target "$STATE/restored"
        echo "restored below $STATE/restored$( [ -d "$STATE/restored/backups" ] && echo /backups)"
        exit 0 ;;
    "") ;;
    *) echo "unknown command: $1" >&2; exit 2 ;;
esac

echo "offsite copy started"
while true; do
    dir="$(newest)"
    if [ -n "$dir" ] && [ "$(cat "$STATE/.last" 2>/dev/null || true)" != "$(basename "$dir")" ]; then
        sh "$0" once || echo "offsite copy FAILED - next attempt in $CHECK_SECONDS seconds" >&2
    fi
    sleep "$CHECK_SECONDS"
done
