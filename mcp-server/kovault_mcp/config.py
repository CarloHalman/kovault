"""Runtime config for the MCP server. DB credentials live ONLY here (from env / secret
file); users' plugins never see them — they talk to the HTTP endpoint.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .tokens import Token, check_unique, parse_token_list, shared_token


def _secret(value_env: str, file_env: str, default: str = "") -> str:
    """Prefer an inline env var, else read a *_FILE path (docker secret), else default."""
    if os.getenv(value_env):
        return os.environ[value_env]
    path = os.getenv(file_env)
    if path and Path(path).is_file():
        return Path(path).read_text(encoding="utf-8").strip()
    return default


@dataclass
class Config:
    db_host: str = os.getenv("KOVAULT_DB_HOST", "localhost")
    db_port: int = int(os.getenv("KOVAULT_DB_PORT", "5432"))
    db_name: str = os.getenv("KOVAULT_DB_NAME", "kovault")
    db_user: str = os.getenv("KOVAULT_DB_USER", "kovault")
    db_password: str = _secret("KOVAULT_DB_PASSWORD", "KOVAULT_DB_PASSWORD_FILE", "")
    auth_token: str = _secret("KOVAULT_AUTH_TOKEN", "KOVAULT_AUTH_TOKEN_FILE", "")
    # tokens with a label and rights, one `label rights token` entry per line (see tokens.py)
    token_list: str = _secret("KOVAULT_TOKEN_LIST", "KOVAULT_TOKEN_LIST_FILE", "")
    mcp_host: str = os.getenv("KOVAULT_MCP_HOST", "0.0.0.0")
    mcp_port: int = int(os.getenv("KOVAULT_MCP_PORT", "8000"))

    @property
    def auth_tokens(self) -> list[str]:
        """Every token the server accepts (B2). Comma-separated so rotation needs no downtime: add
        the new token, roll the clients over, then drop the old one. Read from the same
        env-or-secret-file pair as the DB password, so it is one mechanism, not two.

        EMPTY LIST = the server runs open. That is deliberate — an upgrade must never lock someone
        out of their own vault, since they cannot fix it without a shell — and main.py shouts about
        it at every startup."""
        return [t.strip() for t in (self.auth_token or "").split(",") if t.strip()]

    @property
    def tokens(self) -> list[Token]:
        """Everything the server accepts: the plain tokens above, each with every right, then the
        token list. Raises TokenListError for a list it cannot read, which stops the server at
        start. It never falls back to running open, because that would widen access."""
        plain = [shared_token(t) for t in self.auth_tokens]
        return check_unique(plain + parse_token_list(self.token_list))

    @property
    def dsn(self) -> str:
        return (
            f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
            f"user={self.db_user} password={self.db_password}"
        )
