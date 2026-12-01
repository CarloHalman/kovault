"""Bearer tokens with a label and rights (read, write, admin).

A token hands a program or a place its own access. It says nothing about who is calling: the
user name still comes from the X-Kovault-User header. Nothing here expires; a token is removed
by deleting its entry from the list and restarting the server.

Rights:
- read   lookup, fetch, snippet, rows, export, and the GET /export and GET /page-meta routes
- write  write, janitor, and the POST /relocate-sources and POST /debug-log routes
- admin  the raw sql tool and changing the embedding setting
The rights are tiers: write includes read, and admin includes write and read. `all` is the three
together, the same as admin. A token set the old way, with KOVAULT_AUTH_TOKEN, has all rights.

The list setting (KOVAULT_TOKEN_LIST, or KOVAULT_TOKEN_LIST_FILE) holds one entry per line, or
entries separated by `;` so it fits one line of an env file:

    # label  rights      token
    laptop   write       <token>
    viewer   read        <token>
    ci       admin       <token>

A secret never appears in a repr, a log line or an error message here: the only thing an error
names is the entry number and, for a duplicate, the labels.
"""
from __future__ import annotations

import re
import secrets as _secrets
from dataclasses import dataclass, field

READ, WRITE, ADMIN = "read", "write", "admin"
ALL_RIGHTS = frozenset({READ, WRITE, ADMIN})
# the rights are tiers: each one includes every right below it
_INCLUDES = {READ: frozenset({READ}), WRITE: frozenset({READ, WRITE}), ADMIN: ALL_RIGHTS}

SHARED_LABEL = "shared"               # label of a token set the old way (KOVAULT_AUTH_TOKEN)
MAX_LABEL = 64

# which right each MCP tool and each custom route needs. A tool or a path missing here needs all
# three rights, so a new one added without a line is closed to limited tokens, never open.
TOOL_RIGHT = {
    "lookup": READ, "fetch": READ, "snippet": READ, "rows": READ, "export": READ,
    "write": WRITE, "janitor": WRITE,
    "sql": ADMIN,
}
ROUTE_RIGHT = {
    "/export": READ, "/page-meta": READ,
    "/relocate-sources": WRITE, "/debug-log": WRITE,
}
MCP_PATH = "/mcp"                     # tools are checked per tool, not per path


class TokenListError(ValueError):
    """The token list is malformed. The message never contains a token."""


@dataclass(frozen=True)
class Token:
    label: str
    rights: frozenset
    secret: str = field(repr=False, compare=False)    # never in repr, so never in a traceback

    def allows(self, right: str | None) -> bool:
        """`None` = a tool or path nobody listed: only a token with every right passes."""
        return self.rights >= ALL_RIGHTS if right is None else right in self.rights

    def describe(self) -> str:
        return f"{self.label} ({','.join(r for r in (READ, WRITE, ADMIN) if r in self.rights)})"


def shared_token(secret: str) -> Token:
    return Token(SHARED_LABEL, ALL_RIGHTS, secret)


def as_tokens(tokens) -> list[Token]:
    """Plain strings (the old single-token setting) become full rights tokens."""
    return [t if isinstance(t, Token) else shared_token(t) for t in tokens]


def parse_rights(text: str) -> frozenset | None:
    """`write` -> {read, write}; `admin` or `all` -> everything; None when any word is unknown."""
    words = {w.strip().lower() for w in text.split(",")}
    if "" in words:
        return None
    if words == {"all"}:
        return ALL_RIGHTS
    if not words <= ALL_RIGHTS:
        return None
    return frozenset().union(*(_INCLUDES[w] for w in words))


def parse_token_list(text: str) -> list[Token]:
    """One entry per line, or per `;`: `label rights token`, or `label token` for all rights.
    Blank lines and lines starting with `#` are skipped. Raises TokenListError on anything it
    cannot read, so a typo stops the server at start instead of quietly dropping or widening a
    token."""
    out: list[Token] = []
    n = 0
    for line in re.split(r"[\n;]", text or ""):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        n += 1
        parts = line.split()
        if len(parts) == 3:
            label, rights_text, secret = parts
            rights = parse_rights(rights_text)
            if rights is None:
                raise TokenListError(
                    f"token list entry {n} ({label}): rights must be read, write, admin or all, "
                    "joined by commas")
        elif len(parts) == 2:
            label, secret = parts
            if parse_rights(secret) is not None:      # `ci read` with the token left out
                raise TokenListError(f"token list entry {n} ({label}): the token is missing")
            rights = ALL_RIGHTS
        else:
            raise TokenListError(f"token list entry {n}: expected `label rights token`")
        if len(label) > MAX_LABEL or not label.isprintable():
            raise TokenListError(f"token list entry {n}: the label must be printable and at "
                                 f"most {MAX_LABEL} characters")
        out.append(Token(label, rights, secret))
    return check_unique(out)


def check_unique(tokens: list[Token]) -> list[Token]:
    """The same secret under two labels would leave it to the order which rights it gets, so it
    is refused. The message names the labels, never the secret."""
    seen: dict[str, str] = {}
    for t in tokens:
        if t.secret in seen:
            raise TokenListError(f"the tokens {seen[t.secret]} and {t.label} are the same token")
        seen[t.secret] = t.label
    return tokens


def find_token(presented: str, tokens) -> Token | None:
    """The token that matches what the caller presented, or None.

    compare_digest, never `==`: a plain string compare returns early on the first differing byte,
    which leaks the token's content through response timing. Compared as bytes because
    compare_digest rejects non-ASCII str, and a secret file can contain anything. Every token is
    compared, so the time does not say which one matched."""
    p = presented.encode("utf-8")
    found = None
    for known in as_tokens(tokens):
        if _secrets.compare_digest(p, known.secret.encode("utf-8")) and found is None:
            found = known
    return found
