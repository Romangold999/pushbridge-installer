"""Fail-closed allowlisted payload staging for customer repositories.

This module deliberately does not copy directories recursively. Callers must
supply an explicit list of reviewed source paths.
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath


class PayloadError(RuntimeError):
    """Unsafe or invalid customer payload."""


# Obvious credential formats plus common secret-bearing assignments.
_SECRET_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:access_token|refresh_token|client_secret|api_key|password)\s*[:=]\s*['\"]?[^\s'\"#]{8,}"),
    re.compile(r"(?i)tunnel(?:_token|_secret)\s*[:=]\s*['\"]?[^\s'\"#]{8,}"),
)

_FORBIDDEN_PARTS = {
    ".git", "__pycache__", ".venv", "venv", "node_modules",
    "credentials", "secrets", "logs", "journal", "cache",
}
_FORBIDDEN_NAMES = {
    ".env", ".env.local", ".env.production", "config.json",
    "github-auth.json", "known_hosts", "authorized_keys",
}


def _safe_relative_path(raw: str) -> PurePosixPath:
    if not raw or "\\" in raw:
        raise PayloadError("Payload paths must be non-empty POSIX relative paths.")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise PayloadError(f"Unsafe payload path: {raw!r}")
    if any(part in _FORBIDDEN_PARTS for part in path.parts) or ("runtime" in path.parts and path.parts[0] != "runtime"):
        raise PayloadError(f"Runtime or private directory is forbidden: {raw}")
    name = path.name
    if name in _FORBIDDEN_NAMES or name.startswith(".env"):
        raise PayloadError(f"Credential/config file is forbidden: {raw}")
    if name.endswith((".pem", ".key", ".p12", ".pfx", ".sqlite", ".db")):
        raise PayloadError(f"Private key or runtime database is forbidden: {raw}")
    if name.startswith("id_") or name.endswith((".log", ".journal")):
        raise PayloadError(f"Private or runtime file is forbidden: {raw}")
    return path


def scan_text(path: str, content: str) -> None:
    """Reject likely secrets; false positives must be reviewed, never bypassed."""
    for pattern in _SECRET_PATTERNS:
        if pattern.search(content):
            raise PayloadError(f"Potential secret detected in staged file: {path}")


def build_payload(source_root: str | Path, allowlist: list[str]) -> dict[str, str]:
    """Return UTF-8 text files from an explicit allowlist after safety checks."""
    root = Path(source_root).resolve()
    if not allowlist:
        raise PayloadError("An explicit non-empty source allowlist is required.")
    payload: dict[str, str] = {}
    seen: set[str] = set()
    for raw in allowlist:
        relative = _safe_relative_path(raw)
        normalized = relative.as_posix()
        if normalized in seen:
            raise PayloadError(f"Duplicate payload path: {normalized}")
        seen.add(normalized)
        unresolved = root / Path(*relative.parts)
        if any(part.is_symlink() for part in [unresolved, *unresolved.parents] if part != root):
            raise PayloadError(f"Symlinks are forbidden in payload: {normalized}")
        candidate = unresolved.resolve()
        if root not in candidate.parents:
            raise PayloadError(f"Payload path escapes source root: {normalized}")
        if not candidate.is_file():
            raise PayloadError(f"Allowlisted source file is missing or not regular: {normalized}")
        try:
            content = candidate.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            raise PayloadError(f"Payload file must be readable UTF-8 text: {normalized}") from None
        scan_text(normalized, content)
        payload[normalized] = content
    return payload
