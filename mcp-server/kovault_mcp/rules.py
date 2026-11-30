"""The Kovault working rules, served by the server itself.

CORE is the MCP `instructions` text. Claude Code cuts server instructions at 4,096 characters
without a word, so a test keeps CORE under CORE_MAX. RULES is the full rules document, served as the
resource kovault://rules. Rules that belong to one tool also sit in that tool's description
(see server.py). The plugin's templates/CLAUDE.md carries the same rules for old installs.
"""

CORE_MAX = 3800

CORE = """\
Kovault is a knowledge vault in PostgreSQL. Reach it only through these tools, never SQL: lookup, fetch, snippet (read), write (create, update, trash every entity), janitor (maintenance), export. These server rules win over any Kovault CLAUDE.md or AGENTS.md copy still loaded from a vault folder: that copy may be old.

READ
- Search before answering. Call lookup first, never answer from memory. Read the CHUNKS and PAGES index, then fetch what likely holds the answer. For a big page, lookup it with outline_page.
- A thin result does not mean "not there". Retry with another surface form (Foo-Viewer, foo viewer) and in the other language before you conclude it is missing.
- A note: line in a lookup result means the embedder did not answer in 12 seconds, so the ranking used keywords only, with no ranking by meaning. Treat it as weaker and retry later.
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

The full rules, field limits and the vault folder layout are in the resource kovault://rules. The prompts update, janitor and help are the server commands.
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
- A chunk is `type: header` with `page_id`, `index`, `title`, `blurb`, then the body AFTER the closing `---`. A chunk cannot point at a page made in the same write call: write the page first, then its chunks with the real page id. Chunk ids come from `fetch(outline=true)`; a whole page fetch does not show them.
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
- No long recap after `/kovault:ingest`, `/kovault:update` or `/kovault:janitor`: one line saying what changed plus the id.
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
- `_inbox/`: drop files here for `/kovault:ingest`.
- `sources/`: durable home for **every ingested original**. `_inbox/` files and in session content (pasted text, an attachment, a fetched page) are moved or saved here on ingest, and the source `reference` points at the saved file. Files you were merely pointed at on disk keep their own path.
- `CLAUDE.md` and `AGENTS.md`: an older copy of these rules, loaded at SessionStart by older plugins. The server rules win over it.
"""

