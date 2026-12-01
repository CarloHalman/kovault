"""The Kovault working rules, served by the server itself.

CORE is the MCP `instructions` text. Claude Code cuts server instructions at 4,096 characters
without a word, so a test keeps CORE under CORE_MAX. RULES is the full rules document, served as the
resource kovault://rules. Rules that belong to one tool also sit in that tool's description
(see server.py).

The server prompts update, ingest, janitor and help live here too: they replace the plugin commands
of the same names and need no plugin script.
"""

CORE_MAX = 3800

CORE = """\
Kovault is a knowledge vault in PostgreSQL. Reach it only through these tools, never SQL: lookup, fetch, snippet (read), write (create, update, trash every entity), janitor (maintenance), export. These server rules win over any Kovault CLAUDE.md or AGENTS.md copy still loaded from a vault folder: that copy may be old.

READ
- Search before answering. Call lookup first, never answer from memory. Read the CHUNKS and PAGES index, then fetch what likely holds the answer. For a big page, lookup it with outline_page.
- A thin result does not mean "not there". Retry with another surface form (Foo-Viewer, foo viewer) and in the other language before you conclude it is missing.
- A note: line in a lookup result means the embedder did not answer in 12 seconds, so the ranking used keywords, trigrams and links, with no ranking by meaning. Treat it as weaker and retry later.
- Exact lists and counts: lookup with filters and count=true (precise mode), not rows or sql. rows is the backup path only.
- Ids print as 8 characters. A short prefix works in fetch, snippet and write. An ambiguous prefix errors, never guesses.
- fetch before you edit a page or chunk, so the edit builds on current content.

WRITE
- One write takes a list of ---fenced blocks, the same shape fetch returns. id: present updates that row, absent inserts. A page comes first, its chunks in a later call.
- A wrong key is dropped with a warning. The write tool description lists the keys, enum values, limits and rosters: read it before a new kind of write.
- Trash, never delete. trashed: true trashes, an empty trashed: revives. To supersede a page, write the new one and set the old one lifecycle: archived.
- A write is searchable after a few seconds. To confirm it now, fetch the id, do not lookup. A bad block fails alone: resend only the failed blocks.
- updated_at means content last changed. Trash, revive, lifecycle and janitor leave it alone. For history read the edits log.

AUTHOR
- A page has a title, a description, then chunks, each with a one line blurb and a body. One idea per chunk.
- No parentheses in a title. A version stays plain text (build v1.3).
- Links are [text](kind:uuid), kind page, header, task, decision or source. [[Wikilinks]] resolve by title.
- Put new content in a relevant group, or make one. Groups nest, and a subgroup's entries also sit in the parent group: that is correct, keep it. Never leave a task in no group.
- Decisions go in decisions, agreed work in tasks. Give planned work a real scope and responsible. Add a deadline only when a real external one exists. Set status doing only once work has started.
- Estimate scope and priority from what you know, never leave them empty or default. If it is a guess, say so.
- Write timestamps in words: 10th of December 2020 21:20.

ANSWER
- Do the Kovault calls, then answer. Do not narrate each call. After update or ingest, one line: what changed.
- Lead with the answer. Never restate a fetched page in more words than it holds: quote the line or cite it.
- Name entities by title, never by bare id, unless the user asks for the id.
- Use the nickname from the local config when a name is needed. Never open a reply with it.

The full rules, field limits and the vault folder layout are in the resource kovault://rules. The prompts update, ingest, janitor and help are the server commands.
"""

RULES = """\
# Kovault rules

This Kovault is a knowledge vault. Ingested knowledge lives in PostgreSQL, not in loose files. Reach it only through the Kovault MCP tools and never write SQL. These rules are served by the server and win over any Kovault CLAUDE.md or AGENTS.md copy still loaded from a vault folder.

## Using Kovault
- **Search before answering.** Always `lookup` first and never answer from memory. Read the returned CHUNKS and PAGES index, then `fetch` what likely holds the answer (a whole page, a single chunk, or a task, decision or source). For a big page, ask `lookup` for its outline.
- **A thin `lookup` result does not mean "not there".** The keyword arm does exact token matching, and a strong BM25 hit on one surface form can crowd out a cross-lingual vector hit for the same thing. Retry with another surface form (`Foo-Viewer`, `foo viewer`, `foo app viewer`) and in the other language before you conclude it is missing.
- **A `note:` line in a `lookup` result** means the embedder did not answer within the limit (12 seconds), so the ranking used keywords, trigrams and links only, with no ranking by meaning. Treat it as weaker and retry later for the full ranking.
- **Tools only, never SQL:** `lookup`, `fetch`, `snippet` (read) and `write` (create, update and trash every entity, including group members, task blockers, header sources and group lifecycle; see Writing below). `rows` is the backup path only, and it is logged. To list groups, use `lookup(tables: ["groups"], filters: [])` (precise mode; add a `type` or `name` filter to narrow it).
- **Ids print short** (8 characters) and resolve everywhere: `fetch`, `snippet` and `write` all accept a short prefix back, not just the full uuid. An ambiguous prefix errors and never guesses.
- **`columns`:** `fetch`, and `lookup` in precise mode, take a `columns` param. Omit it for the default fields. `["+extra","-blurb"]` adjusts the default (every entry signed). `["id","title","status"]` replaces it outright (every entry bare). Do not mix the two forms. A group `fetch` also takes `members="full"|"ids"|"count"` to force the roster's shape instead of the default size threshold.
- **Exact lists and counts:** `lookup(filters=[{column, op, value}], count=true)` (precise mode) gives deterministic audits and aggregates, instead of `rows` or `sql`.
- **`groups_include`** filters in precise mode too, so a group scoped count no longer returns the whole table. If an include resolves to no group, both modes return nothing.
- **`fetch` before editing** a page or chunk, so edits build on current content.
- **Superseding a page:** write the new one, then set the old page's `lifecycle: archived`.
- **`group`** related work into projects, topics and areas, loose and flexible (a topic can be a server, another a program; a project can span both).
- **Trash, never delete.** `trashed:` is tri-state on every kind: absent leaves the row's state alone, `true` trashes it, present but empty revives it. Nothing is hard-deleted. One exception: a `type: edit` block with `trashed: true` hard-deletes that audit log row, for pruning noisy log entries, and it is not recoverable.
- **`updated_at` means "content last changed", not "last touched".** Trash, revive, lifecycle changes and janitor passes all leave it alone by design. For real change history, including those state flips, read the row's `edits` log, not `updated_at`.
- Refer to the user by the **nickname** in the local config when a name is needed, and never open a reply with it.

## Writing (the `write` tool)
- One `write` takes a LIST of `---`-fenced templates, the SAME shape `fetch` returns, so you write what you read: `blocks: ["---\\ntype: task\\ntitle: ...\\n---", ...]`. A batch is several blocks in the list.
- `id:` present means UPDATE that row (only the fields you include change; omit a field to leave it, set it empty to clear). `id:` absent means INSERT. An `id:` that matches no live row is an error, not a new row.
- A chunk is `type: header` with `page_id`, `index`, `title`, `blurb`, then the body AFTER the closing `---`. A chunk cannot point at a page made in the same write call: write the page first, then its chunks with the real page id. Chunk ids show after each heading of a whole page fetch, and in the cheaper `fetch(outline=true)`.
- **Junction rosters** reconcile from the block. Present means set to that list, empty means clear all, absent means leave: a task's `blockers:`, a group's `members:` (entity ids), a header's `sources:` (source ids). Each also takes a delta instead: `blockers_add:` and `blockers_remove:`, `members_add:` and `members_remove:`, `sources_add:` and `sources_remove:` touch only the named ids (adding one member to a 142 member group is one line). A block carrying both the full roster and a delta for the same junction is an error. Bracketed lists work, e.g. `members_add: [a, b, c]`, and a roster entry that yields no id is reported in the write result instead of being dropped.
- **Text after the closing fence is stored only for pages and headers.** For a task, decision, source or group block it is not stored: put the text in the `description:` frontmatter field. The write reports it when you do.
- **Task status:** editing a `todo` task's title or description moves it to `doing`, because editing what a task says is the signal that someone is in it. Triage only edits (priority, scope, deadline, responsible) do not, and any `status:` you write wins. The response says so on that block's line.
- **Fire and forget:** usually a few seconds before a new or updated row is searchable via `lookup`, but minutes for a long chunk on a slow embedder. `fetch` by id is instant. To confirm a write immediately, `fetch` the id and do not `lookup`. Each block commits or fails **on its own**: a bad block fails alone, every valid sibling still writes, and the reply ends `N committed, M failed`. Resend only the failed blocks, never the whole batch.
- **Field names by row type** (a wrong key is dropped with a warning, so use these):
  - task: `title`, `description`, `status`, `priority`, `scope`, `deadline`, `responsible`, `lifecycle`
  - decision: `title`, `description`, `by` (who decided), `at` (when), `lifecycle`
  - source: `title`, `description`, `sourcetype`, `reference`, `sha256`, `lifecycle`
  - group: `name`, `description`, `grouptype`, `participants`, `status`, `lifecycle`
- Enum values (a wrong one is rejected with the valid list): status `todo|doing|done`, priority `low|medium|high|urgent`, `lifecycle` (every content table) `live|archived|static`, source type `website|file|server|database` (key `sourcetype:`, required with `reference:` on a new source), group type `project|topic|area` (key `grouptype:`, required with `name:` on a new group; `type:` stays the kind marker, so `group_type:` and `source_type:` are not keys), group `status` `active|completed|idle` (workflow state, separate from `lifecycle`'s visibility). `scope` is freeform text, not an enum: `1 sprint`, `a few days`, whatever fits.

## Output efficiency (spend few tokens)
- Do the Kovault ops, then answer. Do not narrate each `lookup`, `fetch` or write as you go.
- No long recap after `/mcp__kovault__ingest`, `/mcp__kovault__update` or `/mcp__kovault__janitor`: one line per write, in the format `<action> - <title> <table>`.
- Never restate a fetched page or chunk in more words than it holds. Quote the needed line or cite its id; do not re-describe what the user can already read.
- Lead with the answer, skip preamble.
- **Name entities by title, never by bare id.** When you mention a page, task, decision, source or group in chat, refer to it by its title (e.g. "finished the *making-things-better* task"), not its UUID. Ids are for tool calls and links, not for talking to the user. Never print a bare UUID in chat unless the user explicitly asks for the id.

## Authoring (so pages embed and link well)
- **Page shape:** `title`, a `description`, then chunks (headers), each with a one line `blurb` and a `body`. One idea per chunk (keeps each embedding clean).
- **Clean titles:** no parentheses in a title. A version may stay as plain text (`build v1.3`, not `(v1.3)`). Put a content type in the `type` field and any other qualifier in the `description` or `blurb`.
- **Group new content:** when you add pages (or a set of pages), assign them to a relevant existing `group`, or create a new group if none fits. Keep related pages grouped so the graph stays navigable.
- **Links:** markdown `[text](<kind>:<uuid>)`, kind = page, header, task, decision or source. The server parses these into graph edges; fix any misses by rewriting the block's body or description through `write`, because links re-parse on every text edit. Plain `http(s)` links stay text. Obsidian style `[[wikilinks]]` are resolved by title and converted to graph links on save.
- **Timestamps in words**, e.g. `10th of December 2020 21:20`; the server composes embedding text deterministically from your fields.
- **Groups nest, and a subgroup's entries are also in its parent group.** A task may sit in the parent group plus one or more subgroups. That is the real structure, not a rule break; do not remove it from the parent. Don't leave a task in no group. Give planned work a real `scope` and a `responsible`; add a `deadline` only when a real external one exists, never a placeholder date. Set `status: doing` only once work has actually started, not while it is still just planned.
- **Estimating `scope` and `priority`:** don't leave either empty and don't fall back to a default. Estimate from what you know (the description, related tasks, the deadline). If the estimate is a guess, say so when you ask, and state the guess back in your confirmation line.
- **Decisions** go in `decisions` rows, **agreed work** in `tasks`. Every edit is attributed to your username automatically.

## Field limits (enforced by the database; exceed one and the write fails)
- **title** (page, chunk, task, decision, source) and **group name**: **up to 64 characters**, a short label. A longer heading? Use a concise title and keep the full heading in the body.
- **chunk blurb**: **up to 256 characters** (one line summary).
- **page and source description**: **up to 512 characters** (the frontmatter key is `description`; it is stored in a column named `summary`, which is why the wrong name looks plausible).
- **task and decision description**: **up to 1024 characters**.
- **source reference** (path or url): **up to 256 characters**.
- **task scope**: **up to 16 characters**, a short label, e.g. `1 sprint`, `a few days`.
- each **person name** (responsible, participants, contributors): **up to 64 characters**.

## The Kovault folder (the plugin's local folder)
Lives at `vault_path` from `/kovault:setup` (any absolute path: Documents, a project dir, a vault root). Layout:
- `_inbox/`: drop files here for `/mcp__kovault__ingest -inbox`.
- `sources/`: durable home for **every ingested original**. `_inbox/` files and in session content (pasted text, an attachment, a fetched page) are moved or saved here on ingest, and the source `reference` points at the saved file. Files you were merely pointed at on disk keep their own path.
- `CLAUDE.md` and `AGENTS.md`: an older copy of these rules, loaded at SessionStart by older plugins. The server rules win over it.
"""


UPDATE_PROMPT = """\
Harvest step. Writes are always immediate; this is the deliberate "capture what we learned" moment.

1. Review this session's conversation for anything worth keeping: new facts, changed facts, decisions made, tasks agreed, sources used.
2. For each candidate, `lookup` first to see if it already exists:
   - Not present: `write` a new block (a page and chunks, or a task, decision or source as fits).
   - Present but changed: `fetch` it, then `write` the change (supersede a whole page by writing the new one and setting the old page's `lifecycle: archived`).
3. Record decisions as `decisions` rows and agreed work as `tasks`. Link related content with normal `[text](kind:uuid)` markdown: the server turns it into graph edges.
4. Group related items via `write` (a `type: group` block, with `members:` or `members_add:` for the roster) if a project, topic or area is emerging.
5. Task status recheck (scoped). For tasks referenced this session, plus tasks belonging to any project or group discussed this session, check their `status` is still right and fix it with `write` (for example `status: done` on work that finished; `done` stamps `completed_at` automatically). Do NOT sweep every task in the vault: keep it to what this session actually touched.

Keep it tight: only durable knowledge, not chit chat. Report what you wrote as one line per write, in the format `<action> - <title> <table>` (for example `updated - Release notes pages`). No preamble and no recap paragraph.
"""

JANITOR_PROMPT = """\
Run Kovault maintenance with the Kovault `janitor` tool. Pass these flags as the tool's `flags` list: {flags}

- Bare (no flags): diagnose only. It runs the checks, writes a `janitor_reports` row (report, advice, counts) and changes nothing. The checks include the embedder: the server embeds one short string and reports whether the endpoint answered and whether the model's vector width fits the database. The report can also list rows the embed worker gave up on (table, short id and title). Such a row needs an edit, a split into smaller chunks, or a shorter text before it can be embedded.
- The `embedding` setting (endpoint, model, dims, timeout) changes through the tool's `embedding` argument, never by SQL. The server checks the new setting first and stores it only when it works. It needs a token with the admin right, and a model change is refused once rows are embedded.
- `-lint`: fix structure. Renumber header indexes to be contiguous, and prune redundant task dependency edges (drop a direct block that is already implied through an intermediate).
- `-dedupe`: merge duplicate sources (same sha256) and identical headers. Losers are trashed, never deleted.
- `-embed`: re-embed any row with `embedded_at < updated_at` or null. This also retries rows the embed worker gave up on, because they still match that condition. It runs inside the call and walks every matching row one after another, without the worker's give up logic, so it can be slow or stop at a row that cannot be embedded. That row needs an edit, a split or a shorter text.
- `-relink`: re-resolve wikilinks over all live rows, so forward references become graph edges once their targets exist.
- `-normalize-people`: collapse differences in casing in the people fields.

There is no delete flag: nothing is ever hard-deleted, trash is the terminal state. After the run, summarise the returned report and counts for the user.
"""

INGEST_PROMPT = """\
Ingest content into Kovault. You read and structure the content; the server embeds it, links it and attributes it to its source. What to ingest: {source}

1. **Get the content.** A file path: read the file. A URL: fetch the page. `-inbox`: every file in the `_inbox/` folder of the local Kovault folder. Nothing given: the text or attachment the user pasted in this session.
2. **Structure it into a page.**
   - Split at headings H1 to H3; deeper headings stay inside the body of their chunk.
   - Text before the first heading becomes the index 0 chunk titled "(intro)".
   - Write a short page `description` and, per chunk, a one line `blurb` and the body.
   - One idea per chunk, so embeddings stay clean. Do not send a `path`: the server builds each chunk's breadcrumb itself.
   - Chunk titles at most 64 characters. A longer heading gets a short title and keeps the full heading in the body. Other field limits: the resource kovault://rules.
3. **Write the source row first** with `write` (a `type: source` block): `sourcetype`, `reference` (path or URL), the `sha256` of the original and a short `description`. Dedupe first: look for a source with the same `sha256` (`lookup` in precise mode on `sources`). If one exists, do not ingest again: `fetch` it and `write` its `id` with today's date added to the `description` (its created date keeps the first one).
4. **Write the page, then the chunks.** First one `write` block for the page (its `type:` is a free page type such as `note`), with `title` and `description` and no `id:`; the reply carries the new page id. Then one `write` call with a `type: header` block per chunk: `page_id`, `index`, `level`, `title`, `blurb`, `sources: [<the source id>]`, and the body after the closing `---`.
5. **Keep the original in the local Kovault folder.** The session context names it on a line `Kovault folder: <path>`. Its `sources/` folder is the durable home of every ingested original:
   - Pasted text, an attachment or a fetched page: save it into `sources/` (a filename from the title, keep the extension).
   - Files from `_inbox/`: move them into `sources/` after the ingest.
   - Set the source `reference` to the saved path in `sources/`.
   - A file you were only pointed at on disk stays where it is; its `reference` is that path.
   No Kovault folder named, or no local disk: skip this step and keep the URL or the original path as the `reference`.

Report in one line per write, in the format `<action> - <title> <table>`: the page with its chunk count, the source, and where the original was saved. Name any link the server reported as dangling.
"""

HELP_PROMPT = """\
Show the user this list of Kovault commands. Kovault is a knowledge vault backed by Postgres, reached through the Kovault MCP server.

From the server (always available):
- /mcp__kovault__help: this list.
- /mcp__kovault__update: harvest. Review this session and write new or changed knowledge to Kovault now.
- /mcp__kovault__ingest: add pasted text, a webpage, a file, or everything in `_inbox` (give `-inbox`) to Kovault.
- /mcp__kovault__janitor: maintenance. A bare run diagnoses only. The flags -lint, -dedupe, -embed, -relink and -normalize-people do work; give them as separate words after the command.

From the Kovault plugin (it needs the local disk or the shell):
- /kovault:setup: first run. Point the plugin at the MCP endpoint and set your local config (username, nickname, update mode, Kovault folder).
- /kovault:settings: change your local config any time (username, nickname, update mode, endpoint, token, Kovault folder, debug).
- /kovault:export: download Kovault to a folder as an OKF markdown bundle (no AI, no context bloat).

Also remind them how knowledge is reached: you never write SQL. You use the Kovault MCP tools `lookup` (hybrid search), `fetch`, `snippet`, `write` (create, update and trash every entity) and `rows` (backup only). Always `lookup` before answering and `fetch` before editing. The full rules are the resource kovault://rules.
"""
