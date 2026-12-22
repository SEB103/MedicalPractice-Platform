#!/bin/sh
# Restore a backup into a NEW database (never over the running one):
#   restore.sh /backups/2027-01-11 medicalpractice_restore [--media]
# Checks the checksums, creates the database and restores the dump. With --media the media archive
# is unpacked into /srv/media (mount the volume writable only for that). Switching the application
# to the restored database is a manual step (deployment/README.md).
set -eu
dir="${1:?backup folder}"
target="${2:?new database name}"
export PGPASSWORD="$POSTGRES_PASSWORD"
host="${POSTGRES_HOST:-postgres}"

(cd "$dir" && sha256sum -c SHA256SUMS)
if psql -h "$host" -U "$POSTGRES_USER" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$target'" | grep -q 1; then
    echo "database $target already exists - choose a new name" >&2
    exit 1
fi
createdb -h "$host" -U "$POSTGRES_USER" "$target"
pg_restore -h "$host" -U "$POSTGRES_USER" -d "$target" --no-owner --exit-on-error "$dir/database.dump"
echo "database restored into $target"
if [ "${3:-}" = "--media" ]; then
    tar -C /srv -xzf "$dir/media.tar.gz"
    echo "media restored into /srv/media"
fi
