# Server install

The server is `kovault-mcp`, an MCP server over HTTP, and the only part that holds database
credentials. It serves the tools and the server commands. One `write` tool creates and updates
every kind of entry from the same template `fetch` returns. A background worker embeds new and
changed entries. Users' plugins only talk to its HTTP endpoint. The server commands, such as
`/mcp__kovault__update`, come from the server, so any MCP client has them.

## Prerequisites

The first start downloads the Ollama image (about 3.4 GB), the embedding model
`qwen3-embedding:0.6b` (about 0.6 GB), the database image (about 0.4 GB) and the base of the server
image (about 0.1 GB). With your own embedding endpoint, the first two are not needed.

- Docker and Docker Compose.
- An embedding endpoint reachable from the `kovault-mcp` container, OpenAI compatible
  `/v1/embeddings`, with a model whose width you choose at install (step 3). Use the bundled
  [`embedding/`](../embedding/README.md) service or your own.
- Windows with Docker Desktop: the daemon must be able to see the folder you clone into. Where it
  cannot, the secret mounts in step 5 fail with `bind source path does not exist`, naming a file
  that is sitting right there on disk.

## 1. Create the shared network

Both compose projects join it, so `kovault-mcp` reaches the embedder without publishing a port for
it. Once:

```bash
docker network create kovault-net
```

## 2. Set the secrets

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

## 3. Embedding

The server needs an OpenAI compatible `/v1/embeddings` endpoint whose model you choose before the
first start (`KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` in `.env`; the width cannot change after it, and `/kovault:setup` does not ask for it; default
`qwen3-embedding:0.6b` at 1024): the bundled service or your own. The width can be at most 4000,
and the install refuses more, because the vector index cannot hold wider vectors. Setup, models,
the `embedding` setting, and why the bundled service publishes no host port:
[`embedding/README.md`](../embedding/README.md). Its steps start from the repository root, so
`cd ..` first and `cd docker` again for step 4.

The bundled service runs on the CPU, so it starts on any machine. On a host with an NVIDIA GPU and
the NVIDIA Container Toolkit, add the GPU file to every `docker compose` command in `embedding/`:
`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d`.

## 4. Choose what the ports are exposed to

```bash
cp .env.example .env
```

The ports bind to `127.0.0.1` by default, so only this machine can reach them. To reach the vault
from another machine, set `KOVAULT_BIND` in `.env` to one interface address (a VPN or LAN address
is far better than `0.0.0.0`), and set an auth token first. Past loopback, anyone who can route to
the port can read and write the whole vault and download it as a zip.

`KOVAULT_BIND` opens only the MCP port (8000). The database port (5433) stays on this machine
unless `KOVAULT_DB_BIND` says otherwise. Set that only to reach Postgres from another machine,
which skips the token rights and sends data unencrypted.

## 5. Build and run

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

## 6. Verify

```bash
docker compose exec kovault-db psql -U kovault -d kovault -c "\dx"            # vector, pg_search, pg_trgm
docker compose exec kovault-db psql -U kovault -d kovault -c "SELECT key FROM settings;"
```

The MCP server now serves at `http://127.0.0.1:8000/mcp`, or at the address `KOVAULT_BIND` names.
Give that address to the plugin's `/kovault:setup`, which finishes the job: it writes a row and
confirms it becomes searchable, the only proof that the embedder is wired up.

## 7. Identity headers

The server reads the `X-Kovault-User` and `X-Kovault-Actor` HTTP headers, which
`/kovault:setup` sets, to stamp edits. Fallbacks: the `KOVAULT_DEFAULT_USER` and
`KOVAULT_DEFAULT_ACTOR` environment variables of the `kovault-mcp` service.

## 8. Install the plugin

In Claude Code:

```
/plugin marketplace add https://raw.githubusercontent.com/CarloHalman/kovault/main/.claude-plugin/marketplace.json
/plugin install kovault@kovault
/kovault:setup
```

The first line downloads only the plugin index, and the install fetches only the `plugin/` folder,
so the server code never lands on your machine. An install made earlier with
`/plugin marketplace add https://github.com/CarloHalman/kovault` keeps working and updating.

The interactive `/plugin install` can fail right after a fresh `marketplace add` because of a stale
cache. Run the command line instead: `claude plugin install kovault@kovault`.
