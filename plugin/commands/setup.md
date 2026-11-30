---
description: First-run setup — connect Kovault (your knowledge vault / wiki / database) to its backend and write local config.
argument-hint: "[endpoint] [username] [nickname]"
allowed-tools: Bash, Write, Read
---

First-run setup for Kovault. Work through this with the user — it is a conversation, not a
script to run at them. Two of the steps (exposure, embedding) are decisions they should
understand before agreeing to, so explain the choice in one sentence and let them answer.

Prerequisite: the Kovault **server** is running (see *Server install* in the README of the
`kovault` repository, https://github.com/CarloHalman/kovault). If it is not, stop and point them
there first.

## 1. Collect the basics

Use anything provided in `$ARGUMENTS`, otherwise ask concisely:

- **MCP endpoint** — the backend URL, e.g. `http://127.0.0.1:8000/mcp`.
- **Username** — stamped as `edited_by` on every edit (leading identity).
- **Nickname** — how Kovault addresses the user in-session.
- **Update mode** — `auto` (harvest each turn, driven by a directive injected at SessionStart) or
  `manual` (only on `/mcp__kovault__update`).
- **Local Kovault folder** — **ask where they want it** and accept any absolute path. Different
  users keep it in different places: a Documents subfolder, a project directory, a drive root, a
  synced vault, etc. This folder holds the `_inbox/` drop folder and the `sources/`
  folder where in-context originals are saved on ingest.

Also establish **whether the backend runs on this machine**. It changes the next two steps: if it
does, you can do the work; if it does not, you can only tell them what to run over there.

## 2. Exposure — who can reach the vault

Only if the backend is on this machine. Ask which they want, and say what it means:

- **This machine only** (default) — `KOVAULT_BIND=127.0.0.1` in `docker/.env`.
- **One other interface** — a VPN or LAN address, e.g. `KOVAULT_BIND=192.0.2.5`. Prefer this over
  "everything".
- **Everything** — `KOVAULT_BIND=0.0.0.0`. Only behind a firewall they trust.

Anything past loopback means other machines can read **and write** the whole vault and download it
as a zip. If they choose one, check `docker/secrets/kovault_auth_token.txt` is non-empty first,
and if it is empty say so and offer to generate one (`openssl rand -hex 32`) before continuing.
`cp .env.example .env` if `.env` does not exist, set the line, and note that the stack needs
`docker compose up -d` to pick it up.

## 3. The auth token

Every backend route needs `Authorization: Bearer <token>`.

- Backend on this machine: read `docker/secrets/kovault_auth_token.txt`. If it has
  a token, use it. If the file is empty, the server is running open — tell them plainly, and offer
  to set one now (write the file, restart the stack).
- Backend elsewhere: ask them to paste the token from that machine's secret file.

Keep it in `~/.kovault/config.json` as `auth_token`; that is where the hooks read it from. If
there genuinely is no token, set `"auth_token": ""` — the hooks and the MCP registration then
simply send no header, which matches a server running open.

A server can also hold more tokens, each with a label and its own rights: `read` (search and
fetch only), `write` (also write and janitor) and `sql` (also the sql tool). The server's owner sets
them in `docker/.env` as `KOVAULT_TOKEN_LIST`, see `docker/.env.example`; the shared token in
`docker/secrets/kovault_auth_token.txt` keeps full rights. A token from that list goes in
`auth_token` like any other. A call it may not make is refused with a message that names the
missing right, and with a `read` token the test write in step 7 is refused by design: check with a
`lookup` instead and say that writing is not allowed for this token.

## 4. Embedding — and prove the dimension

Only if the backend is on this machine (otherwise ask them to confirm the endpoint over there).

First ask which embedding model and vector width they want. Offer the default, `qwen3-embedding:0.6b`
at 1024, which runs on a CPU. Tell them plainly that a bigger model buys discrimination on
paraphrase heavy queries rather than speed, and that changing the model later means a full re-embed.
Write the answers as `KOVAULT_EMBED_MODEL` and `KOVAULT_EMBED_DIMS` in `docker/.env` before the
database is first created: the vector columns are built at that width.

Then ask whether they already run an embedding endpoint or want the bundled one:

- **Own endpoint** — take its URL. It must be reachable *from inside the kovault-mcp container*.
- **Bundled** — `cd embedding && docker compose up -d` and
  `docker compose exec embedding ollama pull <model>`. Its endpoint is
  `http://embedding:11434` over the shared `kovault-net`; it publishes no host port on purpose.

**Then probe the width — do not guess it from the model name.** A fine-tune or a quantised
variant can carry the same name and a different width. Ask the endpoint to embed one short string
and count what comes back. From the host, against the bundled service:

```bash
docker compose -p kovault exec kovault-mcp python3 -c "
import json,urllib.request
req = urllib.request.Request('http://embedding:11434/v1/embeddings',
    data=json.dumps({'model':'<model>','input':'kovault dimension probe'}).encode(),
    headers={'Content-Type':'application/json'})
print(len(json.load(urllib.request.urlopen(req, timeout=120))['data'][0]['embedding']))"
```

(Substitute their model and endpoint. Run it from inside `kovault-mcp` — that is the container
that has to reach it, and reachability is half of what you are testing. First call may take a
minute while the model loads.)

Read the number:

- **At least the chosen width** → good. Set the `embedding` setting with `"dims": <width>`; the
  client MRL-truncates the extra and normalises. Nothing else to decide.
- **Fewer than the chosen width** → **refuse it and say why.** The vector columns are
  `halfvec(<width>)` in five places plus the hnsw indexes, fixed when the schema was created, and
  the client only truncates **down** — it cannot pad a short vector. A narrower model gives them a
  vault that accepts every write and never becomes searchable, with no error anywhere. If the
  database is not yet created, offer to set `KOVAULT_EMBED_DIMS` to the probed width instead. On an
  existing database, changing the width means a migration and a full re-embed; do not offer that
  here.
- **Probe would not run at all** (no route to the endpoint, not an OpenAI-compatible shape, a
  timeout) → say which, since that is itself the finding: the endpoint is not reachable from the
  container and embedding will not work as configured. If they are confident of the width, take
  their word for it and carry on to the verification in step 7, which will catch it if they are
  wrong.

A slow processor embedder may need a higher `embedding.timeout` (seconds, default 300, a server
setting in the same `settings` table), since the worker sends one row per request and a long chunk
can take minutes.

Write the endpoint/model into the setting:

```sql
UPDATE settings SET value = '{"model":"<model>","endpoint":"<url>","dims":<width>}'::jsonb
WHERE key = 'embedding';
```

## 5. Scaffold the Kovault folder

At the chosen path (create if missing):

```
<vault_path>/
  _inbox/            drop files here for /mcp__kovault__ingest -inbox
  sources/           every ingested original is moved/saved here (durable copy)
```

Use `mkdir -p` for `_inbox/` and `sources/`. Write no `CLAUDE.md` or `AGENTS.md` there: the
working rules come from the server (the resource `kovault://rules`).

## 6. Write the config and register the server

`~/.kovault/config.json`:

```json
{
  "endpoint": "<endpoint>",
  "auth_token": "<token, or empty string>",
  "username": "<username>",
  "nickname": "<nickname>",
  "update_mode": "auto|manual",
  "vault_path": "<the folder from step 1>",
  "debug": false
}
```

Register the MCP server (username goes in a header — the model never sets identity):

```
claude mcp add --transport http kovault "<endpoint>" \
  --header "Authorization: Bearer <token>" \
  --header "X-Kovault-User: <username>" --header "X-Kovault-Actor: ai"
```

Drop the `Authorization` header only if there is genuinely no token.

**Connected but zero tools?** That is not a broken install. Claude Code reads its MCP
configuration once, at session start; the `claude mcp add` above just wrote that configuration
into a session that was already running, so this session has no way to see the new tools until
it re-reads its config. If Kovault now shows as connected but exposes no tools, restart the
session (or start a new one) — step 7 below will then work on the first try.

## 7. Verify — write a row and watch it become searchable

**Do this every time. It is the only step that can tell a working embedder from a broken one.** A
misconfigured endpoint looks exactly like a healthy one: writes keep succeeding while search
quietly stops seeing anything new. The worker retries a refused or dropped connection and a server
error (5xx) with a back off. A timeout or any other error passes the row over; when nothing else
waits, the row gets one retry of up to 600 seconds, and if that fails the worker gives up on the
row until it is edited or the server restarts. Each failure is written to `janitor_reports`, and a
bare `/mcp__kovault__janitor` run lists the rows given up on.

1. `write` a task titled `kovault setup probe <random 6 chars>`.
2. Wait ~10 seconds (writes are fire-and-forget; the embed worker polls every 3s). The probe row
   is short, so it is normally fast, but a slow processor embedder can take longer.
3. `rows` on `tasks` filtered to that title, and check **`embedded_at` is not null**. If it is
   still null, keep polling for up to about 5 minutes before you conclude anything. That is the
   embedder having actually answered — a keyword hit alone would prove nothing, since BM25 finds
   it with no embedding at all.
4. `lookup` with `tables: ["tasks"]` and that random token, and confirm it comes back.
5. `write` it again with `trashed: true` to clean up.

Then report:

- **Worked** — say the vault is connected and embedding, name the endpoint and model, say what the
  exposure ended up as, and remind them `/kovault:settings` changes any of it.
- **Row written but `embedded_at` stayed null after that wait** — say plainly: *the vault is storing but not
  embedding, so nothing written from now on will be findable by meaning.* Check, in order: the
  embedding endpoint resolves from inside `kovault-mcp`, the model is pulled, the `embedding`
  setting matches what the probe used, and `docker compose -p kovault logs kovault-mcp` for embed
  worker warnings, then a bare `/mcp__kovault__janitor` run: its report lists the rows the worker gave up
  on. Do not report success.
- **Nothing written at all** — endpoint, token, or the server being down. `curl -s -o /dev/null
  -w '%{http_code}' <endpoint>` — `401` means the token is wrong, anything else means it is not
  reachable.
