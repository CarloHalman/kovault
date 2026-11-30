---
description: Kovault maintenance (your knowledge vault / wiki / database) — diagnose (bare) or act with flags.
argument-hint: "[-lint] [-dedupe] [-embed] [-relink] [-normalize-people]"
allowed-tools: Bash
---

Run Kovault maintenance via the Kovault `janitor` MCP tool, passing whatever flags are in
`$ARGUMENTS` as the tool's `flags` list (/kovault:janitor).

- **Bare `/kovault:janitor`** (no flags) → diagnose only: runs the checks, writes a `janitor_reports`
  row (report + advice + counts), changes nothing. The report can also list rows the embed worker
  gave up on (table, short id and title). Such a row needs an edit, a split into smaller chunks,
  or a shorter text before it can be embedded.
- **`-lint`** → fix structure: renumber header indexes to be contiguous, and prune redundant
  task-dependency edges (drop a direct block that is already implied through an intermediate).
- **`-dedupe`** → merge duplicate sources (same sha256) and identical headers; losers are
  **trashed, never deleted**.
- **`-embed`** → re-embed any row with `embedded_at < updated_at` or null. This also retries rows
  the embed worker gave up on, because they still match that condition. It runs inside the call and
  walks every matching row one after another, without the worker's give up logic, so it can be
  slow or stop at a row that cannot be embedded. That row needs an edit, a split or a shorter text.
- **`-relink`** → re-resolve wikilinks over all live rows, so forward references become graph
  edges once their targets exist.
- **`-normalize-people`** → collapse differences in casing in the people fields.

There is no delete flag — nothing is ever hard-deleted; trash is the terminal state. After
the run, summarise the returned report and counts for the user.
