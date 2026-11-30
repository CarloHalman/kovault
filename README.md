# Kovault

AI first knowledge vault for Claude Code, inspired by Karpathy's LLM wiki. Knowledge lives in
Postgres. Claude reaches it through an MCP server with a fixed set of tools (`lookup`, `fetch`,
`write` and more). Search is hybrid: meaning, keywords and links between entries. Retrieval comes
in two parts to stay fast and cheap: `lookup` returns a ranked index, `fetch` pulls the page or
chunk you need.

This repository holds both halves: the Claude Code plugin, and the server you host yourself.

```
Claude Code with the kovault plugin       local commands and hooks
        |
        |  HTTP (MCP), with a bearer token
        v
kovault-mcp server                         tools, rules and server commands; the only part
                                           that holds database credentials
        |                          |
        v                          v
Postgres (ParadeDB)                embedding endpoint
pgvector, pg_search, pg_trgm       bundled Ollama or your own, OpenAI compatible
```

## Quick start

On the machine that runs the server, with Docker and Docker Compose:

```bash
git clone https://github.com/CarloHalman/kovault
cd kovault
docker network create kovault-net
cd docker
openssl rand -base64 32 > secrets/kovault_db_password.txt
openssl rand -base64 32 > secrets/kovault_auth_token.txt
cp .env.example .env
docker compose up --build -d
```

The server also needs an embedding endpoint: see step 3 of [Server install](#server-install).

Then in Claude Code:

```
/plugin marketplace add https://raw.githubusercontent.com/CarloHalman/kovault/main/.claude-plugin/marketplace.json
/plugin install kovault@kovault
/kovault:setup
```

The first line downloads only the plugin index, and the install fetches only the `plugin/`
folder, so the server code never lands on your machine. An install made earlier with
`/plugin marketplace add https://github.com/CarloHalman/kovault` keeps working and updating.

Give setup the endpoint `http://127.0.0.1:8000/mcp` and the token from
`docker/secrets/kovault_auth_token.txt`. Setup writes a test entry and confirms it becomes
searchable, which proves the server, the database and the embedder work together.

> Install hiccup? The interactive `/plugin install` can fail right after a fresh
> `marketplace add` (stale cache). Run the CLI instead: `claude plugin install kovault@kovault`.

## Features

Plugin commands:

- `/kovault:setup`: first run. Points the plugin at the MCP endpoint and writes the local config.
- `/kovault:settings`: change the local config (username, nickname, update mode, endpoint, token, Kovault folder, debug).
- `/kovault:export`: download the vault to a folder as an OKF markdown bundle, without AI.

Server commands (served by the Kovault server, so they work in any MCP client):

- `/mcp__kovault__update`: save this session's new or changed knowledge to the vault now.
- `/mcp__kovault__ingest`: add pasted text, a webpage, a file, or everything in `_inbox` (`-inbox`).
- `/mcp__kovault__janitor`: maintenance. A bare run diagnoses; `-lint -dedupe -embed -relink -normalize-people` do work, given as separate words.
- `/mcp__kovault__help`: the command list.

Plain language works too: "update the wiki", "search the vault" or "add this to the database"
route to the right command.

Server:

- Hybrid search: vectors (pgvector), BM25 keywords (pg_search), trigram matching (pg_trgm) and the
  link graph, fused into one ranking.
- One write path: `write` creates and updates every kind of entry from the same template `fetch`
  returns.
- Raw SQL is a separate `sql` tool, off by default. Only an admin opens it on the server; the
  plugin has no say in it.
- A background worker embeds new and changed entries.

Does not: run without Docker, or search by meaning without an embedding endpoint.

## Server install

### Prerequisites

- Docker and Docker Compose.
- An embedding endpoint reachable from the `kovault-mcp` container, OpenAI compatible
  `/v1/embeddings`, with a model whose width you choose at install (step 3). Use the bundled
  [`embedding/`](embedding/) service or your own.
- Windows with Docker Desktop: the daemon must be able to see the folder you clone into. Where it
  cannot, the secret mounts in step 5 fail with `bind source path does not exist`, naming a file
  that is sitting right there on disk.

### 1. Create the shared network

Both compose projects join it, so `kovault-mcp` reaches the embedder without publishing a port for
it. Once:

```bash
docker network create kovault-net
```

### 2. Set the secrets

Steps 2, 4, 5 and 6 all run in `docker/`:

```bash
cd docker
```

Generate both files. Do not copy the `.example` files into place: they hold the literal
placeholders `change-me-before-production` and `change-me-to-a-long-random-string`, and a stack
started on those can be opened by anyone who reads this page.

```bash
openssl rand -base64 32 > secrets/kovault_db_password.txt
openssl rand -base64 32 > secrets/kovault_auth_token.txt
```

The auth token guards every route: the tools, the zip export, everything. An empty file runs
without authentication. The server starts either way and says at every boot which of the two you
chose. The file must exist, or compose refuses to start.

### 3. Embedding

The server needs an OpenAI compatible `/v1/embeddings` endpoint whose model you choose
before the first start (`KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` in `.env`, default
`qwen3-embedding:0.6b` at 1024): the bundled service or your own. Setup, models, the `embedding` setting, and why the
bundled service publishes no host port: [`embedding/README.md`](embedding/README.md). Its steps
start from the repository root, so `cd ..` first and `cd docker` again for step 4.

### 4. Choose what the ports are exposed to

```bash
cp .env.example .env
```

The ports bind to `127.0.0.1` by default, so only this machine can reach them. To reach the vault
from another machine, set `KOVAULT_BIND` in `.env` to one interface address (a VPN or LAN address
is far better than `0.0.0.0`), and set an auth token first. Past loopback, anyone who can route to
the port can read and write the whole vault and download it as a zip.

### 5. Build and run

```bash
docker compose up --build
```

This starts the `kovault` project: `kovault-db` and `kovault-mcp`. The first boot runs
`01-schema.sql` and then `02-init.sql`. The database image is `paradedb/paradedb` (pgvector and
pg_search prebuilt); pg_trgm is stock contrib.

A second stack on the same host: `docker compose -p <other-name> up`. Container names come from
the project, so nothing collides. One trap: compose appends to `ports:` when it merges `-f` files,
so an override that moves a port keeps the original binding too. Tag the key `ports: !override` to
replace it.

### 6. Verify

```bash
docker compose exec kovault-db psql -U kovault -d kovault -c "\dx"            # vector, pg_search, pg_trgm
docker compose exec kovault-db psql -U kovault -d kovault -c "SELECT key FROM settings;"
```

The MCP server now serves at `http://127.0.0.1:8000/mcp`, or at the address `KOVAULT_BIND` names.
Give that address to the plugin's `/kovault:setup`, which finishes the job: it writes a row and
confirms it becomes searchable, the only proof that the embedder is wired up.

### 7. Identity headers

The server reads the `X-Kovault-User` and `X-Kovault-Actor` HTTP headers, which
`/kovault:setup` sets, to stamp edits. Fallbacks: the `KOVAULT_DEFAULT_USER` and
`KOVAULT_DEFAULT_ACTOR` environment variables of the `kovault-mcp` service.

## Configuration

- Plugin: `~/.kovault/config.json`, written by `/kovault:setup` and changed with
  `/kovault:settings`. It holds the endpoint, your username and nickname, the update mode, the
  access token, the Kovault folder and the local debug flag.
- Server ports: `KOVAULT_BIND` in `docker/.env` (default `127.0.0.1`).
- Server secrets: `docker/secrets/kovault_db_password.txt` and
  `docker/secrets/kovault_auth_token.txt`. Never tracked. The token in that file has every right.
- More tokens: `KOVAULT_TOKEN_LIST` in `docker/.env`, one `label rights token` entry each, rights
  `read`, `write` and `sql`, each including the one before. See `docker/.env.example` and
  [`mcp-server/README.md`](mcp-server/README.md#tokens).
- Embedding and worker: the `embedding` and `embed_worker` rows of the `settings` table, see
  [`embedding/README.md`](embedding/README.md). Change `embedding` (endpoint, model, dims and
  `embedding.timeout`, the seconds one embed request may take, default 300) with the `janitor` tool's
  `embedding` argument, which checks it first and needs a token with the `sql` right. Of
  `embed_worker`, `enabled` and `poll_seconds` work; `embed_worker.batch` and
  `embed_worker.max_retries` are still stored but do nothing: the worker always sends one row per
  request.

## Upgrading

The plugin's version is `version` in `plugin/.claude-plugin/plugin.json`; the server's is
`version` in `mcp-server/pyproject.toml`. From 1.6.0 on both carry the same number. Read
[CHANGELOG.md](CHANGELOG.md): one section per version with its migration steps. Read every section
between your version and the current one, not only the newest: migrations stack. Releases are
tagged, so `git diff v1.5.1..v1.6.0` shows everything that changed.

### Restoring a backup taken before 1.5.2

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

### Notes

- BM25 (pg_search) is the one API that varies across ParadeDB releases. When keyword search
  errors, check the `USING bm25 (...) WITH (key_field='id')` indexes and the `col @@@ 'terms'` and
  `paradedb.score(id)` calls against your pinned pg_search version. Vector and graph search are
  stock.
- Only `kovault-mcp` holds database credentials. Users' plugins only talk to its HTTP endpoint.

## Repository layout

- `.claude-plugin/`: the plugin index Claude Code reads. It stays at the root, or existing installs stop updating.
- `plugin/`: the Claude Code plugin. Plugin users get only this folder.
- `tests/`: the plugin's tests.
- `mcp-server/`: the server, a Python package with its tests.
- `docker/`: the compose file, the database schema and the migration files.
- `embedding/`: the optional bundled embedder.

## Tests

```bash
./test.sh
```

It runs the plugin tests (Python standard library only) and the server tests (pytest, no database
needed).

## Licence

Apache License 2.0, see [LICENSE](LICENSE). The copyright holder is named in [NOTICE](NOTICE). Third party parts: [THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES).

Written by Claude Opus 5.5 and earlier Claude models.
