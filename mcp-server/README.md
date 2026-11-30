# kovault-mcp

MCP server for Kovault, a knowledge vault. **Only component holding DB credentials and touching
Postgres.** Users' Claude Code plugins connect to its HTTP endpoint. The model never writes SQL; it
calls these tools and the server does the SQL, embedding, RRF, link parsing and edit logging.

## Tools

| Tool | R/W | What |
|------|-----|------|
| `lookup` | read | Hybrid vector + BM25 + graph search, RRF fusion, cutoff ladder; CHUNKS + PAGES + page-outline; group filters. |
| `fetch` | read | Full page / chunk / task / decision / source / group. |
| `snippet` | read | id/title/summary (or blurb) for expanding links. `ids`/`titles` are LISTS. |
| `rows` | read | Backup raw read of any table (op whitelist, hard limit, every call logged). |
| `sql` | read | Debug-only raw read-only SQL (gated on debug mode, every call logged). |
| `write` | write | Unified create / update / trash for every entity via `---`-fenced blocks; embeds, parses links, page-rename cascade, appends contributors, logs edits. Also reconciles group members, task blockers, header sources and group archive from the block. |
| `janitor` | write | Maintenance: diagnose (bare) + `-lint` / `-dedupe` / `-embed` / `-relink` / `-normalize-people`. |
| `export` | read | Manifest (per-table counts + download path) for a no-AI OKF bundle. Bundle itself streams as a zip from the `GET /export` route, so its contents never enter context. |

## Layout

```
kovault_mcp/
  config.py          env / secret -> DSN, MCP host/port, tokens
  tokens.py          bearer tokens with a label and rights (read, write, sql), the token list parser
  db.py              psycopg3 pool + query helpers + settings loader
  embedding_text.py  deterministic embed-text composition (pure)
  embedding.py       endpoint client (OpenAI-compatible /v1/embeddings)
  timestamps.py      "10th of December 2020" wording (pure)
  links.py           [text](kind:uuid) parser + diff (pure)
  search.py          RRF, cutoff ladder, page aggregation, graph BFS SQL (pure math)
  render.py          fetch/export output formats (pure)
  edits.py           edits-log helper
  server.py          FastMCP app — all tools
  export.py          DB -> OKF bundle: build_bundle (in-memory) feeds the CLI, the zip route, and the export tool
  main.py            entrypoint (HTTP transport)
tests/               unit tests for the pure logic (stdlib unittest, no DB)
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
| `sql` | adds the `sql` tool |

`all` is the three together. A token that may not use a tool does not see it in `tools/list`, and a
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
python -m unittest discover -s tests -v
```
