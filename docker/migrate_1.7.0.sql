-- Kovault 1.7.0 migration: apply to an EXISTING database. Idempotent: safe to run more than once.
-- Adds one nullable column and its index to debug_log. No data changes.
--
--   docker compose exec -T kovault-db psql -U kovault -d kovault < migrate_1.7.0.sql
--
-- WHY: with the server debug setting on, the server writes a debug_log row for every tool call, and
-- the plugin's PostToolUse hook sends the conversation text that led to the call. tool_use_id is the
-- client's id of the call, so the text joins the server's row instead of becoming a second row.
-- Without this column both still work, as two rows per call. Restart kovault-mcp after running it.

BEGIN;

ALTER TABLE debug_log ADD COLUMN IF NOT EXISTS tool_use_id text;
CREATE INDEX IF NOT EXISTS debug_log_tool_use_id ON debug_log (tool_use_id);

COMMIT;
