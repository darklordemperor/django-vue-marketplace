#!/bin/sh
# Daily database and image backups, each one proven by restoring it. Runs in the `backup` service.
#   backup.sh loop             back up now if the newest is older than a day, then keep checking
#   backup.sh now              back up right away
#   backup.sh restore <file>   put a backup back (see docs/infrastructure/production.md)
# PGHOST, PGUSER, PGPASSWORD and PGDATABASE say which database.
set -eu
umask 077
DIR=/backups
SCRATCH="${PGDATABASE}_restore_test"

log() { echo "backup: $*"; }
sql() { psql -qtAX -v ON_ERROR_STOP=1 -d postgres -c "$1"; }

load() { # load <file> <new database>
  sql "DROP DATABASE IF EXISTS \"$2\" WITH (FORCE)"
  sql "CREATE DATABASE \"$2\" TEMPLATE template0"
  pg_restore --exit-on-error --no-owner -d "$2" "$1"
  # A dump that restores but holds nothing is not a backup
  psql -qtAX -v ON_ERROR_STOP=1 -d "$2" -c "SELECT count(*) FROM django_migrations" | grep -qv '^0$'
}

back_up() {
  name="$PGDATABASE-$(date -u +%Y%m%d-%H%M%S).dump"
  rm -f "$DIR"/*.part
  pg_dump --format=custom --file "$DIR/$name.part"
  load "$DIR/$name.part" "$SCRATCH"
  sql "DROP DATABASE \"$SCRATCH\" WITH (FORCE)"
  # Images only get added here. One deleted from the shop stays in the backup.
  mkdir -p "$DIR/media"
  cp -ru /media/. "$DIR/media/"
  # The final name appears only when everything above worked
  mv "$DIR/$name.part" "$DIR/$name"
  find "$DIR" -maxdepth 1 -name '*.dump' -mtime "+${BACKUP_KEEP_DAYS:-14}" -delete
  log "saved and restored $name ($(du -h "$DIR/$name" | cut -f1))"
}

restore() {
  file="$DIR/$(basename "$1")"
  [ -f "$file" ] || { log "no such backup: $1"; ls "$DIR"; exit 1; }
  if [ "$(sql "SELECT count(*) FROM pg_stat_activity WHERE datname = '$PGDATABASE'")" != 0 ]; then
    log "the shop is still using the database. Stop backend, live, worker and beat first."
    exit 1
  fi
  kept="${PGDATABASE}_before_$(date -u +%Y%m%d_%H%M%S)"
  load "$file" "${PGDATABASE}_new"
  # Both renames or neither, so there is always a database with the right name
  psql -qX -v ON_ERROR_STOP=1 --single-transaction -d postgres \
    -c "ALTER DATABASE \"$PGDATABASE\" RENAME TO \"$kept\"" \
    -c "ALTER DATABASE \"${PGDATABASE}_new\" RENAME TO \"$PGDATABASE\""
  cp -ru "$DIR/media/." /media/
  # The folder belongs to the shop's own user, and so must every image in it
  chown -R "$(stat -c %u:%g /media)" /media
  chmod -R u=rwX,go=rX /media
  log "restored $(basename "$file"). The old database is kept as $kept"
}

case "${1:-loop}" in
  now) back_up ;;
  restore) restore "${2:?which file?}" ;;
  loop)
    while true; do
      if ! find "$DIR" -maxdepth 1 -name '*.dump' -mmin -1440 | grep -q .; then
        # Through sh: on Linux the file itself may not have permission to run
        sh "$0" now || log "FAILED, trying again in 10 minutes"
      fi
      sleep 600
    done
    ;;
  *) log "unknown command: $1"; exit 2 ;;
esac
