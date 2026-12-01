# Changelog

One section per version. From 1.6.0 on, each section covers the plugin and the server together,
with the steps an upgrade needs. Read every section between your version and the current one.

Before 1.6.0 the plugin and the server were two repositories with their own version numbers. Their
history follows below, plugin first.

## 1.7.2

- Fixed: `KOVAULT_BIND` opens only the MCP port. The database port 5433 has its own setting, `KOVAULT_DB_BIND`, which stays on `127.0.0.1` by default. Upgrade: whoever reaches port 5433 from another machine today must set `KOVAULT_DB_BIND` in `docker/.env`.
- Fixed: the embedding docs name the `admin` right, not `sql`, for changing the embedding setting.
- Fixed: `/kovault:setup` no longer asks for an embedding model and width after the database exists. It shows what the server uses, and the docs say to set both in `docker/.env` before the first start.
- Changed: the server image turns off the FastMCP update check, so the server makes no outgoing call besides the embedding endpoint.
- Docs: `docs/upgrading.md` starts with a numbered upgrade list, backup first.
- Docs: the upgrade list warns to keep the compose project name `kovault`, or the stack starts on an empty database.
- Docs: the upgrade list says the embedder stays as it is and nothing needs embedding again while model and width stay the same.
- Docs: `docs/upgrading.md` has an "Upgrading from 1.5" part for the move from the former separate server repository.

## 1.7.1

### Upgrade steps

- Rebuild the server image and recreate the database container: `docker compose up --build -d` in
  `docker/`. No schema change and no migration. The new `embedding.query_timeout` setting is
  optional: a database without the key uses 24 seconds.
- Bundled embedder on an NVIDIA GPU: the default compose file in `embedding/` no longer reserves the
  GPU. Add the GPU file to every `docker compose` command in that folder:
  `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d`. Without it, the next
  `up -d` recreates the embedder on the CPU. Hosts without a GPU change nothing.
- Update the plugin and the server together.

### What you notice

- The bundled embedder starts on a machine without an NVIDIA GPU.
- The first start of an empty database no longer logs connection refused lines from `kovault-mcp`.
- A lookup waits 24 seconds for the embedder instead of 12 before it ranks without the vector.
- The README and the server install guide say what the first start downloads.

### Fixed

- Editing a `todo` task's title or description no longer moves it to `doing`. A task's status
  changes only when the write sets `status:`.
- `lookup` now honours its `limit` argument for the ranked chunk and page lists, up to 200. Without
  `limit` it returns at most 9 chunks and 6 pages as before.
- The bundled embedder runs on the CPU by default. The GPU reservation moved to
  `embedding/docker-compose.gpu.yml`, used with one extra `-f` flag.
- The database health check runs over TCP, so `kovault-mcp` starts only after the first boot has
  finished.

### Changed

- The time a lookup waits for the vector of its query is the setting `embedding.query_timeout`,
  default 24 seconds. The janitor's `embedding` argument checks and sets it.

## 1.7.0

### Upgrade steps

- Rebuild both images: `docker compose up --build -d` in `docker/`. The server now runs on FastMCP 4
  (mcp 2.x) and the database Dockerfile changed.
- An existing database needs no change to `docker/.env`. Run the one new migration, which adds a
  column to `debug_log`, then restart `kovault-mcp`:
  `docker compose exec -T kovault-db psql -U kovault -d kovault < migrate_1.7.0.sql` in `docker/`.
  Without it everything works, but with debug on each tool call stays two `debug_log` rows.
- Optional: set `KOVAULT_TOKEN_LIST` in `docker/.env` to add tokens with their own rights. Each entry
  is `label rights token`, entries separated by `;`.
- Fresh installs only: `KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` choose the embedding model and
  vector width (defaults `qwen3-embedding:0.6b` and 1024).
- With the server debug setting on, the server writes one `debug_log` row per tool call. With the
  plugin's local debug on too, the plugin adds the user message and the assistant text to that row.
  A plugin older than 1.7.0 still writes a row of its own.
- Update the plugin and the server together. A 1.7.0 plugin against a 1.6.x server gets no rules.

### What you notice

- The working rules come from the server, so they match the server you run. The plugin no longer
  carries them.
- The commands update, ingest, janitor and help are now server prompts: `/mcp__kovault__update`,
  `/mcp__kovault__ingest`, `/mcp__kovault__janitor` and `/mcp__kovault__help`. The plugin commands
  of those names are gone, `/kovault:ingest` included. The session start hook names the local
  Kovault folder, so ingest still saves originals to `sources/` and empties `_inbox/`.
- A bare janitor run checks the embedder: whether it answers and whether its vector width fits the
  database. The janitor's new `embedding` argument changes the embedding setting after the same
  check, for a token with the `admin` right only. Setup uses both instead of SQL.
- The vault `CLAUDE.md` and `AGENTS.md` that the old plugin wrote are renamed to `CLAUDE.md.bak` and
  `AGENTS.md.bak` once, so they no longer repeat the rules. Only a file that starts with the old
  rules heading is renamed; one the user wrote is left alone.
- `write` warns about likely mistakes and hints at the key you probably meant.
- `fetch` shows chunk ids next to headings.
- Several tokens, each with read, write or admin rights. The rights are tiers: write includes read,
  and admin includes write and read. Admin means full database access: it opens the `sql` tool,
  which keeps its name, and lets a token change the embedding setting.
- The plugin `sql` gate on debug mode is gone. The server checks the admin right per token.
- The `rows` tool reads only the vault's own tables, and `debug_log` needs the admin right.
- The install refuses an embedding width above 4000, the limit of the vector index.
- Relocating sources matches whole folder names and can be run again.
- On Windows the hooks fall back to `python` when `python3` is missing.
- The plugin no longer carries the rule about opening no reply with the nickname.
- The bundled embedder image is pinned to a fixed version.
- The plugin no longer refuses a repeat fetch of an unchanged page. Claude Code tells the server
  nothing about which session a call comes from, so the check could not move to the server, and
  the PreToolUse hook is gone.

### Fixed

- Tokens: several tokens with rights.
- Rules: rules served by the server.
- Export: check written files against the live tables, order group members by id.
- Fetch: cap the referenced by list at 20, show chunk sources, chunk ids next to
  headings, accept `id` and `ids`, strip quotes from the members value.
- Lookup: say the embedder is unreachable, vector arm fills with an iterative index scan,
  hide archived chunks in the outline, list real columns after an unknown column, accept
  `eq` and match uuid columns by prefix, resolve a short id in `outline_page`.
- Sql and debug: logging text matches the code, ignore write words in quotes and comments,
  record tool calls that raise in `debug_log`.
- Write: expand short ids in body links, group name on a group update, no duplicate task
  warning on unrelated titles, name the field on a bad timestamp, warn when a body edit
  leaves the blurb, rebuild a chunk path when its title changes, warn when an update drops
  index, hint the key meant for dropped keys, explain a missing group or source type,
  drop quotes around a chunk title, take the kind of a block from its id, refuse a
  trash block that changes other fields, read block style lists in rosters, read
  YAML block scalars, allow a `---` line inside a code fence, keep a chunk body when an
  update omits it.
- Server commands: ingest served by the server, janitor checks and sets the embedding.
- Hooks: fetch dedup removed, the plugin's debug text joins the server's row.
- Texts: page fetch shows chunk ids, export command names and flags, debug_log
  in rows and sql, one report format, no chunk path in ingest, embedding README and
  worker settings, setup registers at user scope, server README, small tool text
  slips, settings, hooks and token texts agree.
- Docker: choose the embedding model and width at install.
- Found testing on real data: a model that is not pulled yet no longer gives rows up as too
  slow, token rights are tiers, so an admin token can change the embedding setting, the server reports the Kovault version, the database gets 1 GB of shared memory so
  a restore builds every vector index.
- Licence: a NOTICE file names the copyright holder, the plugin folder carries LICENSE and
  NOTICE, plugin.json declares the licence, the server package names its author,
  THIRD-PARTY-LICENSES covers the base images and transitive dependencies.
- Plugin: no false warning at SessionStart, since the port probe is gone, update reports one line per write, the
  name rule no longer opens every reply, a task may be in several groups, field names per row
  type, three 1.5.2 behaviours documented, documentation address as bind example, setup
  uses paths of this repository, document `embedding.timeout`, embed worker failure handling
  in setup, no promise of seconds before a row is searchable, explain the lookup `note:`
  line, janitor help covers relink and normalize, janitor help covers rows the worker
  gave up on, setup points at this repository, the README diagram puts the rules on the
  server, the export 401 message names the real token places, the relocate script sends
  the token, the settings command no longer explains server settings by SQL.

## 1.6.0

The plugin and the server now live in one repository and share one version number.

### Upgrade steps

- Plugin: new installs use the index link in the README, which downloads only the plugin. An
  existing install updates as usual.
- Server: rebuild the `kovault-mcp` image from this repository: `docker compose up --build -d` in
  `docker/`. No schema change and no migration.
- If you cloned the former separate server repository, clone this repository instead. The server
  folders `mcp-server/`, `docker/` and `embedding/` sit at its root, with the same contents as
  before.

### Fixed

- One long chunk no longer stops all embedding. The embed worker sends one row per request and
  passes over a row that fails or times out. When nothing else waits, a passed over row gets one
  more try of up to 600 seconds; after that the worker gives up on it until the row is edited or
  the server restarts. Every failure is written to `janitor_reports`, and a bare janitor run lists
  the rows given up on.
- The time limit of one embed request is now a setting: `embedding.timeout`, default 300 seconds.
  The settings `embed_worker.batch` and `embed_worker.max_retries` no longer have an effect.
- Embedded text is cut at 12,000 characters, since the embedder reads no further.
- A lookup waits at most 12 seconds for the embedder. After that it ranks by keywords, trigrams and
  links only, and says so in a `note:` line.

### Changed

- One `test.sh` at the root runs the plugin and the server tests.

## Plugin history before 1.6.0

### 1.5.1

- **Setup registers the vault at user scope.** It used the CLI's default local scope, so the vault
  existed only in the directory setup ran in. Run `/kovault:setup` once to replace an old entry.
- **Templates say `description`, not `summary`.** The server drops `summary:` on a page, so new
  pages lost their description.
- **Repository history was rewritten.** Old commit hashes are gone. An existing clone recovers with
  `git fetch origin` and `git reset --hard origin/main`, which discards local edits to tracked files.

### 1.5.0

This section covers the plugin half of the release. The server half, including the schema
migration and the tool removals this plugin's docs now describe, is under 1.5.0 in Server history
before 1.6.0, below. Read it too if you run the server yourself.

#### Breaking / requires action

- **The backend now requires `Authorization: Bearer <token>` once you set one**, and this plugin
  sends it on every HTTP call it makes: the MCP registration (`/mcp`), the export script
  (`/export`), and both hooks (`/page-meta`, `/debug-log`). **If you upgrade the plugin before
  setting a token on the backend, nothing changes**: no `auth_token` in
  `~/.kovault/config.json` means no header is sent, which is exactly the no-auth behaviour the
  backend still accepts with an empty token file. Once you do set a token on the backend, run
  `/kovault:setup` (or change `username`/`endpoint` via `/kovault:settings`, which re-registers
  automatically) so the plugin picks the token up and re-registers the MCP connection with the
  header.
- **A `401` is handled per caller, never left to crash anything:** the export script exits with a
  message pointing at `auth_token` and `/kovault:setup`; the fetch-dedup PreToolUse hook and the
  debug-log PostToolUse hook fail open exactly as they already do on a timeout or DNS miss, with a
  one-line stderr note that distinguishes a 401 from silence. No path ever prints the token.
- **Five backend tools are gone:** `insert`, `update`, `delete`, `group`, `link`. Everything they
  did now goes through `write`. The backend-side steps (schema migration, network, port exposure)
  aren't part of this plugin: 1.5.0 in Server history before 1.6.0, below, carries the full migration.
- **Templates rewritten for the 1.5.0 schema.** `CLAUDE.md`/`AGENTS.md` no longer describe
  `freshness`/hot-warm-cold, a group's `archived:` key, an all-or-nothing write, or a `scope`
  enum. In their place: tri-state `trashed:`/revive, `lifecycle:`, group `status`, the
  `_add:`/`_remove:` roster deltas, the `columns:` parameter, group member modes, and short ids.
  If you've customized your own copies of these templates off the old ones, diff against the new
  versions: the conversion table lives in 1.5.0 in Server history before 1.6.0, below.
- **`-freshness` is gone** from the janitor command, its argument hint, the help listing and the
  top-level README: the backend column it recomputed no longer exists. An unrecognized janitor
  flag is now reported by name with the list of valid ones, instead of quietly running a bare
  diagnose (this bit someone running `-freshness` out of muscle memory: it used to run, say
  nothing, and leave them believing a pass had happened).

#### Fixed
- `settings.md` said the local `debug` flag unlocks the raw `sql` tool. It doesn't any more:
  that gate moved server-side on the backend in 1.5.0. The doc now says the local flag controls
  PostToolUse logging only, and gives the SQL an admin runs on the backend to open `sql`.
- `ingest.md`'s chunk-attribution instructions named a `source_ids:` key that never existed; the
  real junction key is `sources:`.
- `ingest.md` and `update.md` no longer instruct the model to use `insert`/`update`/`delete`/
  `link`/`group`: those tools are gone in 1.5.0; both files were rewritten to route the same
  steps through `write` instead.

#### New in setup
- `/kovault:setup` now captures the backend's auth token: reads the local secret file when the
  backend runs on the same machine, otherwise prompts to paste it. Stored in
  `~/.kovault/config.json` as `auth_token`, same place the hooks already read private config from.
- `/kovault:setup` walks port exposure and probes the embedding endpoint's dimension from inside
  the container, then ends by writing a row and confirming it becomes searchable: the only thing
  that actually proves the embedder is wired up end to end.
- MCP re-registration (needed after changing `username`/`endpoint`, or after setting a token) is
  now one script (`kovault_register_mcp.py`) instead of a hand-composed two-part shell sequence
  that used to be duplicated across two files.

#### Documentation
- Four new rules in the templates: every task belongs to exactly one project group; planned work
  needs a real `scope` and a `responsible`; a `deadline` only when a real external one exists;
  `status: doing` when work actually starts, with scope/priority estimated from what's known
  rather than left empty, and the guess said back when confirming.
- `scope`'s 16-character limit is documented: it's freeform text now, and an unbounded guess
  would hit a database error.
- Recency semantics documented: `updated_at` moves only on content changes (trash, revive,
  lifecycle flips and janitor passes deliberately leave it alone), so anything needing true change
  history should read the `edits` log instead of `updated_at`.
- Search recall documented as a real limitation, not silently left implicit: the keyword arm
  matches tokens exactly, so a strong BM25 hit can crowd out a cross-lingual vector hit: retry
  the other surface form or the other language when a `lookup` comes back thin.
- A note on why Kovault can show as connected with zero tools right after setup (a session that
  read its MCP config before `/kovault:setup` wrote it), not a broken install.

## Server history before 1.6.0

### 1.5.2

Bugfixes. No schema-breaking change and no new capability. Three of these are the same shape: the
call reported success and quietly did the wrong thing.

1. **Backups restore again.** `f_unaccent` called `unaccent` unqualified, and `pg_restore` runs with
   an empty `search_path`, so every table carrying a `*_norm` generated column failed to create and
   the restore collapsed. The function now resolves the extension's real schema and pins
   `search_path`. **A dump taken before 1.5.2 still carries the old function** (`pg_dump` writes it
   as it stood in the source database), so for those, run `docker/migrate_1.5.2.sql` against the
   empty target *first*, then restore into it. Run the migration on your live database too and dumps
   you take from then on restore with a plain `pg_restore`. See Upgrading in the README.

2. **Bracketed lists lost their first and last entry.** `members_add: [a, b, c]` linked only `b`;
   two ids linked none; one id linked none. The brackets were not stripped, so the outer entries
   arrived as `[a` and `c]` and resolved to nothing, and the write still reported success. The
   same splitter is now used everywhere, so the documented bracketed form works, and a roster entry
   that yields no id is reported instead of dropped.

3. **The person arrays stored the brackets as names.** Same root cause, worse effect:
   `participants: [user1, user2]` wrote `'[user1'` and `'user2]'` into `participants` / `responsible` /
   `contributors` as literal names. That is silent corruption rather than a lost value. If you wrote
   a bracketed person list on 1.5.0 or 1.5.1, check those columns for entries starting `[` or ending
   `]`.

4. **`groups_include` did not filter in precise mode.** A group-scoped count returned the whole
   table. Ranked mode was already correct. Both modes also returned everything when an include
   resolved to no group at all; they now return nothing, which is the honest answer.

5. **Body text on a block that does not render one is now reported.** A `task` / `decision` /
   `source` / `group` block whose detail sat after the closing fence had it silently discarded
   while the write reported success: `description:` is a frontmatter field for those types. Pages
   and headers legitimately carry a body and stay quiet.

6. **Two stacks can share a host.** `container_name` was hardcoded, and container names are global
   to the host, so a second stack collided no matter what `-p` project name was passed. Both keys
   are gone; names now come from the project. The README notes the related trap that compose
   *appends* to a `ports:` list when merging `-f` files rather than replacing it.

7. **Vectors are locked out of every tool result in one place** instead of per tool, so a newly
   added tool cannot reopen the hole. No leak existed (`rows` already filtered and no other
   surface selected embeddings). This is hardening, not a fix. Raw vector access stays available
   through the debug-gated `sql` tool.

### 1.5.1

Documentation fixes found by installing 1.5.0 from a clean clone and following the README
literally. No code or schema change; the server is identical to 1.5.0.

1. **The install steps did not run as written.** Steps 2, 4, 5 and 6 each began with `cd docker`,
   so every one after the first failed with `No such file or directory`. The directory change is
   now stated once, and step 3 says how to get back from `embedding/`.

2. **The secret files were copied but never edited.** Step 2 copied
   `secrets/kovault_db_password.txt.example` and `secrets/kovault_auth_token.txt.example` into
   place and no later step said to change them, so anyone following the README exactly deployed
   with the published placeholders `change-me-before-production` and
   `change-me-to-a-long-random-string` as their database password and auth token. Step 2 now
   generates both with `openssl rand -base64 32` instead of copying, and the compose file's
   comments say the same. **If you installed 1.5.0 by following the README, check
   `docker/secrets/` for those two strings and replace them.**

3. **Docker Desktop on Windows** must be able to see the directory you clone into. Where it
   cannot, the secret mounts fail with `bind source path does not exist` naming a file that is
   present on disk. Noted in the prerequisites.

### 1.5.0

This section covers the server half of the release. The plugin half is under 1.5.0 in Plugin
history before 1.6.0, above.

#### Breaking changes

1. **`freshness` gone.** `pages.freshness` (hot/warm/cold/static/archived/trashed) is dropped.
   Every content table (pages, headers, tasks, decisions, sources, groups) now carries
   `trashed_at` (null = live) and `lifecycle` (live/archived/static) instead, so trash/revive/
   lifecycle work identically everywhere, not just on pages. A page write that still sends
   `freshness:` does not error: the key is unrecognized, so the value is silently dropped and the
   write's result line carries a `warning: unknown key 'freshness'` note that says the value was dropped
   while the rest of the block still commits. A caller that doesn't surface warnings will believe
   the change took effect when it did not. Send `lifecycle:`/`trashed:` instead; mapping below.
2. **`archived_at` gone.** `groups.archived_at` is dropped; use `lifecycle: archived` on the group
   instead. Archiving a group now cascades: any task left with no other live group is archived
   too (state-only, so it doesn't touch the task's `updated_at`).
3. **`scope` is no longer an enum.** `tasks.scope` was the closed `task_scope` enum
   (minutes/hours/days/weeks); it's now freeform `varchar(16)` text ("1 sprint", "2 weeks",
   anything up to 16 characters). Existing values keep their meaning. Rows still carrying the
   pre-1.3.0 silent default are nulled during migration: `scope` was `NOT NULL DEFAULT 'minutes'`
   until 1.3.0, so tasks created before then hold a `'minutes'` nobody chose. The `edits` log
   distinguishes a deliberate write from an inherited default, so a scope you actually picked
   survives. How many rows that touches depends on your vault's age.
4. **Five wrapper tools removed:** `insert`, `update`, `delete`, `link`, `group`. Everything they
   did is reachable through `write` (junction rosters and tri-state `trashed:` closed the last
   gaps). Conversion table below.
5. **Authentication is enforced on every route**: `/mcp` and the four custom routes
   (`/export`, `/relocate-sources`, `/page-meta`, `/debug-log`) now require
   `Authorization: Bearer <token>`. An empty token file still runs open (today's behaviour) with a
   loud startup warning naming every exposed surface; set a token to close it. See Migration.
6. **Published ports bind to loopback by default, and the bundled embedder no longer publishes a
   host port at all.** This one fails silently rather than loudly if you miss it; see Migration.
7. **Export frontmatter shape changed:** `trashed:`/`lifecycle:` replace `freshness:`. Anything
   parsing an exported OKF bundle needs updating.

#### Migration for an existing install

**Back up the database first** (`pg_dump` or your usual method). The down migration restores
schema shape, not data; see step 2.

**1. Three deployment steps that hard-fail `docker compose up` if skipped.**

```bash
docker network create kovault-net        # both compose projects now join it, so kovault-mcp
                                         # reaches the embedder without a published port
cd docker
touch secrets/kovault_auth_token.txt     # must EXIST; empty keeps today's no-auth behaviour
cp .env.example .env                     # binds published ports to loopback
```

**2. Run the schema migration** before deploying the 1.5.0 server image:

```bash
psql "$KOVAULT_DSN" -f docker/migrate_1.5.0.sql
```

Idempotent (safe to re-run), ~0.27s rehearsed against a restored copy of a production-sized
vault. It drops `pages.freshness` and `groups.archived_at`, adds `trashed_at`/`lifecycle` to all
six content tables, converts `tasks.scope` to freeform text, and adds `groups.status`.

If you need to roll back to a pre-1.5.0 server, `docker/migrate_1.5.0_down.sql` restores the old
**shape**, but it cannot restore the old **data**. Read its header before running it. Unrecoverable
on rollback:

- Freeform `scope` values that aren't one of the four old labels (minutes/hours/days/weeks) are
  blanked to `NULL` before the column converts back to the enum.
- Rows the up migration nulled do not come back as `'minutes'`: nothing distinguishes them
  from a task whose scope was always unset. (The up migration only nulls rows that inherited
  the pre-1.3.0 `NOT NULL DEFAULT 'minutes'`, identified through the `edits` log; a scope
  anyone actually chose is left alone. How many that is depends on your vault.)
- `groups.status` is dropped outright with the column: no pre-1.5.0 equivalent exists for it.
- Every live page comes back `'hot'`; the hot/warm/cold split itself isn't permanently lost,
  since it was always derived from page age and a pre-1.5.0 server's `/janitor -freshness`
  recomputes the buckets on its first run, but nothing that happened while lifecycle was live
  and not "hot" is reconstructed automatically.
- `lifecycle` on headers/tasks/decisions/sources has no pre-1.5.0 home at all: an archived or
  static task, decision, source or chunk comes back indistinguishable from a live one.
- A trashed group comes back as `archived_at = now()`, not the time it was actually archived:
  the original timestamp was never carried forward by the up migration.

**3. The silent one: repoint the embedding endpoint if you use the bundled embedder.** The
bundled embedder no longer publishes port `11434` on the host. If your `embedding` setting still
points at `http://host.docker.internal:11434`, the embedder goes dead the moment you restart on
1.5.0, **with no error anywhere**: the embed worker treats a dead endpoint as a temporary blip
and backs off forever, so writes keep succeeding and search just quietly stops including anything
written since. Repoint it:

```sql
UPDATE settings SET value = jsonb_set(value, '{endpoint}', '"http://embedding:11434"')
WHERE key = 'embedding';
```

Then `docker compose up -d` both projects and run `/kovault:janitor -embed` to catch up anything
written while it was pointed at nothing. Confirm it took: `/kovault:janitor` reports
`stale_embeddings=0` once the queue has drained.

Would rather keep the host port? Re-add `ports: ["127.0.0.1:11434:11434"]` to
`embedding/docker-compose.yml` and leave the setting alone, but bind it to loopback, not to every
interface as it was before.

**4. Converting an old client off the five removed wrappers:**

| Old tool | Use instead |
|---|---|
| `insert` | `write` with a block that has no `id:` |
| `update` | `write` with a block that has `id:` |
| `delete` | `write` with `id:` and `trashed: true` |
| `group` (create/update/archive) | `write` with a `type: group` block |
| `group list` | `lookup(tables=["groups"], filters=[])` (precise mode) |
| `link` | no call at all: write the reference as `[text](kind:uuid)` or `[[wikilink]]` markdown inside the body/description of a `write` block; the server parses it into a graph edge |

**5. `freshness:` → `lifecycle:`/`trashed:` mapping:**

| Old `freshness:` value | New |
|---|---|
| `hot` / `warm` / `cold` | `lifecycle: live` (the three age-derived buckets collapse into one) |
| `static` | `lifecycle: static` |
| `archived` | `lifecycle: archived` |
| `trashed` | `trashed: true`, tri-state now: omit leaves trash state alone, `true` trashes, an explicitly *empty* `trashed:` line revives. Works identically on every entity, not just pages. |
| group `archived_at` set | `lifecycle: archived` on the group |

Any client still sending `freshness:` breaks functionally, not loudly (see breaking change 1
above); switch it to `lifecycle:`/`trashed:`.

**6. Exports.** Anything parsing an OKF export bundle needs updating: exported frontmatter
carries `trashed:` and `lifecycle:` keys where it used to carry `freshness:`.

#### New in the write path
- Batched writes are no longer all-or-nothing: each block runs in its own savepoint, so one bad
  block in a multi-block batch fails alone and the response ends with an
  `N committed, M failed` summary, so a resend only needs to carry the failed blocks.
- Column-limit and type errors are now reported per field, per block, naming the actual value's
  length and the column's limit, instead of surfacing a raw Postgres error. This includes array
  columns (`responsible`, `participants`, `contributors`), whose element limits weren't checked
  before.
- `=`/`ilike` filtering is now array-aware on `lookup` precise mode and on `rows`: filtering on
  `responsible` used to silently return nothing.
- `members_add:`/`members_remove:` (and the same for a task's `blockers:` and a header's
  `sources:`) touch part of a roster without resending the whole list.
- Canonical-person matching is now one shared function used by identity resolution, the write
  boundary and the janitor pass. Case is preserved as typed; duplicates differing only by case
  collapse together.
- Editing a `todo` task's title or description now flips it to `doing` automatically at the write
  boundary. Triage-only edits (priority/scope/deadline/responsible) do not, and an explicit
  `status:` you send always wins.
- An unlinked task is now offered a plausible page/decision match from the existing trigram
  probe; a planned task with no owner names the default it's about to apply.
- The table-argument quote strip lost in the v1.3 rewrite is restored (now on all three surfaces
  that take a raw table name), with a regression test.

#### New in the read path
- The renderer now reflects whatever columns a row actually carries instead of a hand-maintained
  field list per kind: a column added to a table renders with no code change.
- `columns:` parameter on `fetch` and `lookup` precise mode: `["+col","-col"]` adjusts the
  default set, `["col1","col2"]` replaces it outright (the two forms can't be mixed). Naming a
  vector or generated column is refused with a message rather than silently dropped; `id` can't
  be dropped at all.
- ids on the read path are truncated to 8 characters for display; a short unique prefix resolves
  the same as a full id everywhere a `write` block takes one. Exports still carry full ids, so
  they stay restorable.
- `rows` no longer does `SELECT *`. Serializing one embedded `halfvec(4000)` column used to cost
  roughly **13,000 tokens for a single embedded chunk**; the same chunk now costs about **232**.
- Group fetch takes `members: "full"|"ids"|"count"`. On the largest group in a test vault,
  `"count"` mode cut the fetch from **735 tokens to 133**.
- `snippet` no longer raises a raw `InvalidTextRepresentation` error out of the tool on a
  malformed id: it returns a message instead.

#### New in janitor
- Archiving a group cascades `lifecycle: archived` to its tasks in one statement, state-only (no
  cascaded task's `updated_at` moves, none flips to `doing`). Each cascaded task's edit row
  records `cascaded_from_group`, so a later unarchive can tell a task that came along for the
  ride from one archived deliberately.
- The duplicate-group report replaces two counts that had never once fired on real data with two
  capped, evidence-bearing lists: name-similarity (excluding numbered series like `grp-4`/`grp-6`)
  and content-overlap (Jaccard, not containment, restricted to same-type pairs). Report only:
  nothing here writes.

#### Security
- Every route requires `Authorization: Bearer <token>`; tokens are a comma-separated list so a
  rotation can run old and new together, compared with `secrets.compare_digest`.
- The `sql` tool's debug gate moved server-side (`UPDATE settings SET value='true' WHERE
  key='debug'` on the backend): a client-side setting can no longer turn it on by itself.
- Published ports default to `${KOVAULT_BIND:-127.0.0.1}`; the bundled embedder publishes no host
  port at all.
- `/kovault:setup` now probes the embedding endpoint's dimension from inside the container and
  refuses anything under 4000 dims, and finishes by writing a row and confirming it becomes
  searchable.

#### Housekeeping
- Dead code removed: unused `_EMBEDDED_FIELDS`/`_embedded_field_changed`, and
  `set_updated_at_pages()` (kept only inside the migration pair, where the down migration needs
  it back).
- Every remaining reference to the janitor's `-freshness` flag is corrected: janitor's own
  docstring, its argument hint, both READMEs, the help listing. An unrecognized janitor flag is
  now named and rejected instead of silently running a plain diagnose.
- `write`'s docstring no longer points at `read_sql` (a tool that exists nowhere in either repo);
  it points at `rows`. `snippet`'s parameters now say its `ids:`/`titles:` are LISTS explicitly:
  a singular `id:` was silently ignored, indistinguishable from a genuine miss.
- `settings.md` (plugin repo) is corrected to say the local debug flag controls PostToolUse
  logging only, not the `sql` gate: that moved server-side, above.

`mcp-server/pyproject.toml` and `kovault_mcp.__version__` go to `1.5.0` with this release.
