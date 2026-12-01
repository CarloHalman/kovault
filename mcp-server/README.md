# kovault-mcp

MCP server for Kovault, a knowledge vault. **Only component holding DB credentials and touching
Postgres.** Users' Claude Code plugins connect to its HTTP endpoint. The model never writes SQL; it
calls these tools and the server does the SQL, embedding, RRF, link parsing and edit logging.

## Tools

| Tool | R/W | What |
|------|-----|------|
| `lookup` | read | Hybrid vector + BM25 + trigram + graph search, RRF fusion, cutoff ladder; CHUNKS + PAGES + page-outline; group filters. |
| `fetch` | read | Full page / chunk / task / decision / source / group. |
| `snippet` | read | id/title/summary (or blurb) for expanding links. `ids`/`titles` are LISTS. |
| `rows` | read | Backup raw read of the vault's own tables (op whitelist, hard limit, every call logged). `debug_log` needs the `admin` right. |
| `sql` | admin | Debug-only raw SQL with full database access (gated on debug mode, every call logged). |
| `write` | write | Unified create / update / trash for every entity via `---`-fenced blocks; embeds, parses links, page-rename cascade, appends contributors, logs edits. Also reconciles group members, task blockers, header sources and group archive from the block. |
| `janitor` | write | Maintenance: diagnose (bare, includes an embedder check) + `-lint` / `-dedupe` / `-embed` / `-relink` / `-normalize-people`. Its `embedding` argument changes the embedding setting after the same check and needs the `admin` right. |
| `export` | read | Manifest (per-table counts + download path) for a no-AI OKF bundle. Bundle itself streams as a zip from the `GET /export` route, so its contents never enter context. |

## Rules and commands

The server also serves the working rules and the commands, so they match the server in use:

- Instructions: a short core sent at connect time (`rules.CORE`, kept under 3,800 characters).
- Resource `kovault://rules`: the full rules.
- Prompts: `update`, `ingest`, `janitor`, `help`, shown in Claude Code as `/mcp__kovault__<name>`.

## Layout

```
kovault_mcp/
  config.py          env / secret -> DSN, MCP host/port, tokens
  tokens.py          bearer tokens with a label and rights (read, write, admin), the token list parser
  db.py              psycopg3 pool + query helpers + settings loader
  blocks.py          the `---`-fenced block parser behind `write`
  rules.py           server instructions, the kovault://rules resource and the prompt texts
  embed_worker.py    background worker that embeds new and changed rows
  embedding_text.py  deterministic embed-text composition (pure)
  embedding.py       endpoint client (OpenAI-compatible /v1/embeddings)
  timestamps.py      "10th of December 2020" wording (pure)
  links.py           [text](kind:uuid) parser + diff (pure)
  search.py          RRF, cutoff ladder, page aggregation, graph BFS SQL (pure math)
  render.py          fetch/export output formats (pure)
  edits.py           edits-log helper
  server.py          FastMCP app: tools, prompts, resource, routes and middleware
  export.py          DB -> OKF bundle: build_bundle (in-memory) feeds the CLI, the zip route, and the export tool
  main.py            entrypoint (HTTP transport)
tests/               tests (pytest, no database needed); regressions/ holds one per fixed issue
```

## Run locally (without Docker)

```bash
python -m venv .venv && . .venv/bin/activate
pip install .
export KOVAULT_DB_HOST=localhost KOVAULT_DB_USER=kovault KOVAULT_DB_NAME=kovault KOVAULT_DB_PASSWORD=...
python -m kovault_mcp.main            # serves http://0.0.0.0:8000/mcp
```

## Identity

`edited_by` / `actor` are never model-set. The plugin injects them via `X-Kovault-User` /
`X-Kovault-Actor` HTTP headers (configured by `/kovault:setup`). Server falls back to
`KOVAULT_DEFAULT_USER` / `KOVAULT_DEFAULT_ACTOR` env.

## Tokens

Every request needs `Authorization: Bearer <token>`. The token in `KOVAULT_AUTH_TOKEN` (or
`KOVAULT_AUTH_TOKEN_FILE`, comma separated for rotation) has every right. `KOVAULT_TOKEN_LIST` (or
`KOVAULT_TOKEN_LIST_FILE`) adds tokens with a label and rights, one `label rights token` entry per
line or per `;`:

| Right | Tools and routes |
|-------|------------------|
| `read` | `lookup`, `fetch`, `snippet`, `rows`, `export`, `GET /export`, `GET /page-meta` |
| `write` | adds `write`, `janitor`, `POST /relocate-sources`, `POST /debug-log` |
| `admin` | adds the `sql` tool and the janitor `embedding` argument |

The rights are tiers: each one includes the rows above it, so `admin` and `all` are the same. A token that may not use a tool does not see it in `tools/list`, and a
call to it is refused with a message naming the missing right; a route answers 403. A token says
nothing about who is calling: the name still comes from the `X-Kovault-User` header. Tokens do not
expire: remove the entry and restart. The server logs each token's label and rights at start and
the label in `debug_log`, never a token. A list it cannot read stops the server at start.

## Deploy-time check

Confirm the BM25 predicate/score API (`col @@@ 'terms'`, `paradedb.score(id)`) and the
`USING bm25` index syntax against the pinned pg_search version in the DB image. That is the one
piece varying across ParadeDB releases. Everything else is stock PG16 + pgvector.

## Tests

```bash
python -m pytest -q
```

Or `./test.sh` at the repository root, which runs the plugin tests too.
