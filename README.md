# Kovault

AI-first knowledge vault for Claude Code, inspired by Karpathy's LLM-wiki. Knowledge lives in
Postgres. Claude reaches it through an MCP server over a fixed tool set (`lookup`, `fetch`,
`write`, …). Raw SQL is a separate `sql` tool, off by default, opened only by an admin on the
backend; the plugin has no say in it. Search is hybrid semantic + keyword + graph. Two-part
retrieval keeps recall fast and cheap: `lookup` returns a ranked index, `fetch` pulls the page or
chunk you need.

This is the **plugin**. Install it, point it at your own Kovault backend you host yourself.

> **No backend?:** https://github.com/CarloHalman/kovault-backend

## Install

```
/plugin marketplace add https://github.com/CarloHalman/kovault
/plugin install kovault@kovault
/kovault:setup
```

`/kovault:setup` connects the plugin to your backend endpoint (`http://<your-host>:8000/mcp`),
writes `~/.kovault/config.json`, scaffolds your local Kovault folder. If your backend requires an
access token, setup captures it and registers the MCP connection with the `Authorization` header.
Token stored in `~/.kovault/config.json` alongside your other private values.

> **Install hiccup?** The interactive `/plugin install` can fail right after a fresh `marketplace add`
> (stale cache). If it does, run the CLI instead: `claude plugin install kovault@kovault`.

## Upgrading

Your version is the `version` field in `plugin/.claude-plugin/plugin.json`. Read
[CHANGELOG.md](CHANGELOG.md): one section per version,
each with its migration steps. Read every section between yours and the current one, not only the
newest. Raw diff instead? Releases are tagged: `git diff v1.3.3..v1.5.0`, or GitHub's compare view.

## Commands

- **/kovault:setup** — first run: point the plugin at the MCP endpoint, set local config.
- **/kovault:settings** — change local config (username / nickname / update mode / debug).
- **/kovault:ingest** — add pasted text, a webpage, attached files, anything in `_inbox`.
- **/kovault:update** — harvest this session's new/changed knowledge into Kovault now.
- **/kovault:janitor** — maintenance: bare diagnoses; `-lint -dedupe -embed -relink -normalize-people` do work.
- **/kovault:export** — download Kovault to a folder as an OKF markdown bundle (no AI).
- **/kovault:help** — the command list.

Natural language works too: "update the wiki", "search the vault", "add this to the database" all
route to the right command.
