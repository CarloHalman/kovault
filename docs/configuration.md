# Configuration

## Plugin

`~/.kovault/config.json`, written by `/kovault:setup` and changed with `/kovault:settings`. It
holds the endpoint, your username and nickname, the update mode, the access token, the Kovault
folder and the local debug flag.

## Server

- Ports: `KOVAULT_BIND` in `docker/.env` (default `127.0.0.1`) for the MCP port 8000, and `KOVAULT_DB_BIND` (default `127.0.0.1`) for the database port 5433.
- Secrets: `docker/secrets/kovault_db_password.txt` and `docker/secrets/kovault_auth_token.txt`.
  Never tracked. The token in that file has every right.
- Embedding model and width of a new install: `KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` in
  `docker/.env`, set before the first start. The width cannot change afterwards, and `/kovault:setup` does not ask for it. It can be at most 4000: a larger value is refused at install.
- Outgoing calls: the server calls only the embedding endpoint. The image sets `FASTMCP_CHECK_FOR_UPDATES=off`, so FastMCP does not look for a newer version on pypi.org at start.

## More tokens

`KOVAULT_TOKEN_LIST` in `docker/.env` adds tokens, one `label rights token` entry each, separated
by `;`. The rights are `read`, `write` and `admin`, each including the one before:

- `read`: search and fetch.
- `write`: also `write` and `janitor`.
- `admin`: full database access. It opens the `sql` tool and lets a token change the embedding
  setting.

See `docker/.env.example` and [`mcp-server/README.md`](../mcp-server/README.md#tokens).

## Embedding and worker

The `embedding` and `embed_worker` rows of the `settings` table, see
[`embedding/README.md`](../embedding/README.md).

- `embedding` holds the endpoint, the model, the dims, `embedding.timeout` and
  `embedding.query_timeout`. `timeout` is the seconds one embed request may take (default 300).
  `query_timeout` is the seconds a lookup waits for the vector of its query (default 24); after
  that the lookup ranks by keywords, trigrams and links only and says so in a `note:` line. A
  database without the `query_timeout` key uses 24. Change them with the `janitor` tool's
  `embedding` argument, which checks the setting first and needs a token with the `admin` right.
- `embed_worker`: `enabled` and `poll_seconds` work. `embed_worker.batch` and
  `embed_worker.max_retries` are still stored but do nothing: the worker always sends one row per
  request.
