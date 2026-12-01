-- Second init script (runs after 01-schema.sql on first boot). Seeds server settings.
-- Admin-tunable later via SQL or a future admin flow.

-- Graph, ONLY if Apache AGE is re-added (the default build uses a recursive CTE):
-- LOAD 'age';
-- SET search_path = ag_catalog, "$user", public;
-- SELECT create_graph('kovault');   -- projected from links

-- Default server settings. The `embedding` endpoint must be an OpenAI-compatible /v1/embeddings
-- server the kovault-mcp CONTAINER can reach. The default is the bundled ../embedding/ service
-- over the shared kovault-net, no host port, so nothing else on the network can use your GPU.
-- Point it anywhere else (an Ollama you already run, another box) and it just works, as long as
-- the model emits the width chosen at install time: the schema is halfvec(N) and the client only
-- MRL-truncates DOWN, so a model narrower than N produces a vault that accepts writes and never
-- becomes searchable. Swap models by repointing here, then /janitor -embed to re-embed everything.
-- __EMBED_MODEL__ and __EMBED_DIMS__ are filled in by 01-build.sh on first boot.
-- Keep this row in step with DEFAULT_SETTINGS in mcp-server/kovault_mcp/db.py.
INSERT INTO settings (key, value) VALUES
  ('rrf_k',          '60'),
  ('ladder_chunks',  '{"r": 0.70, "floor": 3, "cap": 9}'),
  ('ladder_pages',   '{"r": 0.75, "floor": 1, "cap": 6}'),
  -- `timeout` is the per-request HTTP timeout for the endpoint, in seconds. The worker sends one
  -- row per request; a CPU-served model can need minutes for a long chunk. A row that times out is
  -- passed over, retried once with a longer limit, then given up and listed by the janitor.
  -- `query_timeout` is how long a lookup waits for the vector of its query, in seconds. After that
  -- the lookup ranks without the vector and says so. A missing key means 24.
  ('embedding',      '{"model": "__EMBED_MODEL__", "endpoint": "http://embedding:11434", "dims": __EMBED_DIMS__, "timeout": 300, "query_timeout": 24}'),
  -- Background embed worker. Seeded so an admin can actually see and tune it; it used to exist
  -- only as a Python fallback, which meant the knobs were invisible from the settings table.
  -- `enabled` and `poll_seconds` work. `batch` and `max_retries` are still stored but do nothing:
  -- the worker sends one row per request.
  ('embed_worker',   '{"enabled": true, "poll_seconds": 3, "batch": 8, "max_retries": 3}'),
  -- Server-side gate for the raw `sql` tool. OFF by default: it is a debugging
  -- aid, and the gate has to live here rather than in a client hook a non-plugin caller skips.
  ('debug',          'false')
ON CONFLICT (key) DO NOTHING;
