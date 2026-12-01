# Embedding service (standalone)

Generic OpenAI-compatible embedding endpoint (Ollama), kept in its **own** compose project so it
stays reusable. Kovault is one consumer; anything joining the shared `kovault-net` network can
point at the same `http://embedding:11434/v1` endpoint.

Kovault does not require *this* service. `kovault-mcp` calls whatever URL sits in the DB
`embedding` setting (see `../docker/02-init.sql`). This is a convenient default.

## The dimension requirement

**The model must emit at least as many dimensions as the vector width.** A new install builds its
vector columns at the width set in `docker/.env` (`KOVAULT_EMBED_DIMS`, default 1024 for
`qwen3-embedding:0.6b`). The client MRL-truncates **down** only. A model narrower than the columns
gives you a vault that accepts writes and never becomes searchable: the embed worker gives up on
each row and writes the failure to `janitor_reports`. A bare `/mcp__kovault__janitor` run catches it
earlier: it asks the endpoint for one vector and reports its width against the columns. A bigger
model buys discrimination on paraphrase heavy queries, not speed. The width can be at most 4000:
the install refuses more, because the vector index cannot hold wider vectors.

## Option A: an endpoint you already run

Any `/v1/embeddings` server. Put its URL in the `embedding` setting (see Point Kovault at it). Must be reachable
*from inside the kovault-mcp container*: a service on `kovault-net` by name,
`http://host.docker.internal:11434` for something on this host, or a normal URL for another box.

## Option B: the bundled service

The quick start in the main README runs these commands. Setup's check that a new entry becomes
searchable fails without a working embedder, so start one before `/kovault:setup`.

```bash
docker network create kovault-net   # once, shared with the kovault project, see ../README.md
                                     # -> "Create the shared network"
cd embedding
docker compose up -d
# pull the embedding model you chose (its width must be at least KOVAULT_EMBED_DIMS):
docker compose exec embedding ollama pull qwen3-embedding:0.6b
```

Ollama then serves the OpenAI-compatible API at `http://embedding:11434/v1`, reachable only from
containers on `kovault-net`. It publishes no host port. Ollama has no authentication of its own, so
a published port would hand your CPU, GPU and model store to anyone who can reach the machine. The
shared network gives `kovault-mcp` the access it needs without that exposure.

It runs on the CPU by default, so the commands above work on any machine. With an NVIDIA GPU and the
NVIDIA Container Toolkit installed, start it with the GPU file as well, and use the same two `-f`
flags for every later `docker compose` command in this folder:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

The GPU is used only while embedding. `OLLAMA_KEEP_ALIVE` unloads the model from memory five
minutes after the last request.

## Point Kovault at it

Set `KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` in `../docker/.env` **before first boot**: they
fill the `embedding` setting and the vector width. The seeded setting:

```json
{"model": "qwen3-embedding:0.6b", "endpoint": "http://embedding:11434", "dims": 1024, "timeout": 300, "query_timeout": 24}
```

`endpoint` is the base URL; the server appends `/v1/embeddings`. `dims` is the width the client
truncates to, and it must match the `halfvec(N)` in the schema. Default
`http://embedding:11434` reaches this service over `kovault-net`, no host port involved.
`timeout` is the seconds one embed request may take. `query_timeout` is the seconds a lookup waits
for the vector of its query before it ranks without it; a database that lacks the key uses 24.

Afterwards, change it with the `janitor` tool's `embedding` argument, for example
`embedding: {"endpoint": "http://192.0.2.5:11434"}`. The server asks the new endpoint for one vector,
checks its width against the columns, and stores the setting only when it works. It needs a token
with the `admin` right.

## Changing the model later

Not offered yet. Vectors of two models cannot be compared, so a new model needs every row embedded
again, and `-embed` only redoes rows that changed or never got a vector. The janitor therefore
refuses a model change once rows are embedded; a new endpoint serving the same model is fine. A
model emitting fewer dims than the columns cannot be used without a schema change and a full
re-ingest.
