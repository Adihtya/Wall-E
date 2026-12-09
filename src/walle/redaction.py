"""Secret redaction — strip keys/tokens from all logs and artifacts (Step 6)."""

from __future__ import annotations

import re
from typing import Any

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # OpenAI-style keys: sk-... / sk-proj-...
    (re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{8,}"), "sk-…"),
    # GitHub tokens
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{10,}"), "gh…"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{10,}"), "gh…"),
    # AWS access key ids
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AKIA…"),
    # JWTs
    (re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "jwt…"),
    # Authorization: Bearer ...
    (re.compile(r"(?i)(bearer\s+)\S+"), r"\1…"),
    # key=value / key: value assignments (full env-var name captured,
    # e.g. WALLE_LLM_API_KEY=... — a leading \b fails after '_')
    (
        re.compile(
            r"(?i)([A-Za-z0-9_-]*(?:api[_-]?key|access[_-]?token|auth[_-]?token|token|password|passwd|secret|daemon[_-]?token)[A-Za-z0-9_-]*)"
            r"(\s*[:=]\s*)['\"]?[^\s'\"]+"
        ),
        r"\1\2…",
    ),
]


def redact(text: str) -> str:
    """Return text with secrets replaced by redacted placeholders."""
    out = text
    for pattern, replacement in _PATTERNS:
        out = pattern.sub(replacement, out)
    return out


def redact_value(value: Any) -> Any:
    """Recursively redact strings inside dicts/lists/tuples."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {k: redact_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_value(v) for v in value]
    return value
