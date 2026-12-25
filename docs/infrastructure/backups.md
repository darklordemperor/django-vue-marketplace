# Automated backups and verified restore

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## How do we know a database backup can actually be restored before we need it?

A dump file that has never been restored can fail silently when an incident happens. The production stack runs a dedicated `backup` container that takes daily PostgreSQL custom-format dumps and immediately proves each dump by restoring it into a disposable scratch database before marking it complete.

[![Daily verified backup and safe atomic restore workflow](verified-backup-restore.jpg)](verified-backup-restore.jpg)

```mermaid
flowchart TD
    A["pg_dump --format=custom to .part"] --> B["Restore into scratch DB"]
    B --> C["Verify django_migrations count > 0"]
    C --> D["Drop scratch DB and copy /media"]
    D --> E["Atomic rename .part to .dump"]
    E --> F["Prune dumps older than BACKUP_KEEP_DAYS"]
```

[deploy/backup.sh · L23–36](../../deploy/backup.sh#L23-L36)

```sh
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
```

The script writes to a `.part` file first, restores it into `${PGDATABASE}_restore_test`, checks that `django_migrations` is non-empty, copies uploaded product images from `/media` into `/backups/media`, and only then renames `.part` to `.dump`. Its Compose healthcheck fails if no `.dump` file succeeded within the last 26 hours (`-mmin -1560`).

[deploy/backup.sh · L38–56](../../deploy/backup.sh#L38-L56)

```sh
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
```

Restoring refuses to run while `backend`, `worker`, or `beat` still hold open connections. It loads the chosen dump into `${PGDATABASE}_new` and performs a single-transaction `ALTER DATABASE ... RENAME` swap so the live database is never missing and the pre-restore database stays preserved as `${PGDATABASE}_before_<timestamp>`.

## Failure and recovery

Backups live on the host under `BACKUP_DIR` (default `./backups`, kept for `BACKUP_KEEP_DAYS=14`). Copying that folder off the host to another machine or object store is still an operator responsibility: a local disk failure or theft would destroy both the live volume and `./backups`. Because backups are daily logical dumps rather than continuous WAL archiving, point-in-time recovery between daily dumps is not available.

## How to check

The `production` job in [ci.yml](../../.github/workflows/ci.yml#L127-L140) runs an end-to-end backup and restore drill on every CI build: it creates a marker file in `media/`, runs `backup.sh now`, adds a dummy table and removes the marker, stops the app services, runs `backup.sh restore`, restarts the stack, and asserts the marker file returned while the post-backup table disappeared.

Related · [Production with Docker](production.md) · [PostgreSQL schema](postgresql.md)

---

Previous · [Production with Docker](production.md) · Next · [PostgreSQL schema](postgresql.md)
