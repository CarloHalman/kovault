# Kovault

AI first knowledge vault for Claude Code, inspired by Karpathy's LLM wiki. Knowledge lives in
Postgres and Claude reaches it through an MCP server. Search mixes meaning, keywords and links
between entries. `lookup` returns a ranked index and `fetch` pulls the page or chunk you need.
This repository holds both halves: the Claude Code plugin, and the server you host yourself.

```
Claude Code with the kovault plugin      local commands and hooks
        |  HTTP (MCP), bearer token
        v
kovault-mcp server                       tools, rules and server commands; the only part
        |                    |           that holds database credentials
        v                    v
Postgres (ParadeDB)          embedding endpoint (bundled Ollama or your own)
```

## Quick start

On the machine that runs the server, with Docker and Docker Compose:

```bash
git clone https://github.com/CarloHalman/kovault
cd kovault
docker network create kovault-net
cd embedding
docker compose up -d    # runs on the CPU; with an NVIDIA GPU use the next line instead
# docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
docker compose exec embedding ollama pull qwen3-embedding:0.6b
cd ../docker
openssl rand -base64 32 > secrets/kovault_db_password.txt
openssl rand -base64 32 > secrets/kovault_auth_token.txt
cp .env.example .env
# Another embedding model or width? Set KOVAULT_EMBED_MODEL and KOVAULT_EMBED_DIMS in .env now: the width cannot change after the first start.
docker compose up --build -d
```

The `embedding` commands start the bundled embedder. Setup needs it to confirm that search works. It
runs on the CPU by default. With an NVIDIA GPU and the NVIDIA Container Toolkit, start it with the GPU
file instead, as the commented line shows, and keep both `-f` flags on every later `docker compose`
command in `embedding/`, or the next `up -d` moves it back to the CPU. To use your own, see [Server install](docs/server-install.md#3-embedding). The first start downloads the
Ollama image (about 3.4 GB), the embedding model `qwen3-embedding:0.6b` (about 0.6 GB), the database
image (about 0.4 GB) and the base of the server image (about 0.1 GB). Then in Claude Code:

```
/plugin marketplace add https://raw.githubusercontent.com/CarloHalman/kovault/main/.claude-plugin/marketplace.json
/plugin install kovault@kovault
/kovault:setup
```

Give setup the endpoint `http://127.0.0.1:8000/mcp` and the token from
`docker/secrets/kovault_auth_token.txt`. It writes a test entry and confirms it becomes searchable.
Every step, with checks and install notes: [Server install](docs/server-install.md).

## Features

- `/kovault:setup` and `/kovault:settings`: first run, and the local config (username, nickname, update mode, endpoint, token, Kovault folder, debug).
- `/kovault:export`: download the vault to a folder as an OKF markdown bundle, without AI.
- `/mcp__kovault__update`: save this session's new or changed knowledge now.
- `/mcp__kovault__ingest`: add pasted text, a webpage, a file, or everything in `_inbox` (`-inbox`).
- `/mcp__kovault__janitor`: maintenance. Bare, it diagnoses; `-lint -dedupe -embed -relink -normalize-people` do work.

`/mcp__kovault__help` lists them. Plain language works too: "update the wiki". Raw SQL is a separate
`sql` tool for admin tokens only. Does not: run without Docker, or search by meaning without an embedder.

## Configuration and upgrading

Settings, tokens (`KOVAULT_TOKEN_LIST`) and embedding: [Configuration](docs/configuration.md). Read [CHANGELOG.md](CHANGELOG.md)
for every version you skip, and [Upgrading](docs/upgrading.md). Folders: [Repository layout](docs/layout.md).

## Tests

`./test.sh`

## Licence

Apache License 2.0, see [LICENSE](LICENSE). The copyright holder is named in [NOTICE](NOTICE). Third party parts: [THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES).

Written by Claude Opus 5.5 and earlier Claude models.
