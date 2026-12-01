# Upgrading

The plugin's version is `version` in `plugin/.claude-plugin/plugin.json`; the server's is `version`
in `mcp-server/pyproject.toml`. From 1.6.0 on both carry the same number. Read
[CHANGELOG.md](../CHANGELOG.md): one section per version with its migration steps. Read every
section between your version and the current one, not only the newest: migrations stack. Releases
are tagged, so `git diff v1.5.1..v1.6.0` shows everything that changed.

## Upgrade

Run these in `docker/` of your clone, in this order. Coming from the former separate server
repository (1.5 or older)? Do [Upgrading from 1.5](#upgrading-from-15) first.

Keep the compose project name `kovault` and do not use `-p`. Another name starts the stack on an
empty database, because the data is in the volume `kovault_kovault-data`.

1. Back up: `docker compose exec -T kovault-db pg_dump -U kovault -d kovault -Fc > backup.dump`
2. Update the clone: `git pull`. Read [CHANGELOG.md](../CHANGELOG.md) for every version you skip.
3. Rebuild and restart the stack: `docker compose up --build -d`
4. Run the `docker/migrate_<version>.sql` file of each skipped version that has one, oldest first.
   The changelog says which. For 1.7.0:
   `docker compose exec -T kovault-db psql -U kovault -d kovault < migrate_1.7.0.sql`
5. Restart the server: `docker compose restart kovault-mcp`
6. Update the plugin to the same version as the server.

The embedder is not part of an upgrade. The one you run, the bundled one or your own, stays as it
is. Nothing needs embedding again as long as the model and the vector width stay the same.

## Upgrading from 1.5

A 1.5 server came from the former separate server repository, which had the same `docker/` layout.
The new repository has no `docker/.env` and no secret files, so compose refuses to start until you
copy them. The data stays in the volume `kovault_kovault-data`. The paths below are placeholders.

```bash
# in docker/ of the old clone: back up, then stop the old stack. Never add -v.
docker compose exec -T kovault-db pg_dump -U kovault -d kovault -Fc > backup.dump
docker compose down

# clone this repository, then copy the settings and secrets into its docker/
git clone <this-repository-url> /path/to/kovault
cp /path/to/old-clone/docker/.env /path/to/kovault/docker/
cp /path/to/old-clone/docker/secrets/*.txt /path/to/kovault/docker/secrets/
```

Then follow the [Upgrade](#upgrade) list from step 3, in `/path/to/kovault/docker/`. Step 1 is done
and the clone is fresh.

## Restoring a backup taken before 1.5.2

Dumps from 1.5.1 and earlier do not restore with a plain `pg_restore`. `f_unaccent` shipped
without a pinned `search_path`, `pg_restore` runs with an empty one, and every table with a
`*_norm` generated column fails to create. The dump is fine; the restore is what breaks.

Run the migration against the empty target first, then restore into it:

```bash
psql "$KOVAULT_DSN" -f docker/migrate_1.5.2.sql   # on the new, empty database
pg_restore -U kovault -d kovault your-backup.dump
```

The dump's own `CREATE FUNCTION f_unaccent` then fails with `already exists`, `pg_restore`
carries on, and the fixed function is the one the generated columns use. Run `migrate_1.5.2.sql`
on your live database too, so dumps you take from now on restore without this.

Whatever the dump's age, read the restore log afterwards. Errors that say `already exists` are
expected. Any other error is not. A missing vector index shows up as a failed `CREATE INDEX`,
for example `headers_embedding_idx`. Build it by hand:

```sql
SET max_parallel_maintenance_workers = 0;   -- builds without shared memory workers
CREATE INDEX headers_embedding_idx ON headers USING hnsw (embedding halfvec_cosine_ops);
```

## Notes

BM25 (pg_search) is the one API that varies across ParadeDB releases. When keyword search errors,
check the `USING bm25 (...) WITH (key_field='id')` indexes and the `col @@@ 'terms'` and
`paradedb.score(id)` calls against your pinned pg_search version. Vector and graph search are
stock.
