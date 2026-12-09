"""Claim extractor — Step 16.

Turns an agent's final message / PR description / ticket into a testable
claims checklist. Each claim gets a type (test / build / behavior / other)
and a short rationale for why it matters.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Claim:
    id: str
    text: str
    claim_type: str  # test | build | behavior | other
    rationale: str
    verified: bool = False
    evidence_ref: str | None = None


_CLAIM_KEYWORDS: dict[str, list[str]] = {
    "test": ["test", "pytest", "jest", "passing", "coverage", "spec"],
    "build": ["build", "compile", "lint", "typecheck", "tsc", "mypy"],
    "behavior": ["works", "fixes", "resolves", "handles", "returns", "displays"],
    "other": [],
}


def _classify(text: str) -> str:
    low = text.lower()
    for claim_type, keywords in _CLAIM_KEYWORDS.items():
        if claim_type == "other":
            continue
        if any(k in low for k in keywords):
            return claim_type
    return "other"


def extract_claims(agent_text: str, baseline_sha: str | None = None) -> list[Claim]:
    """Split agent text into individual claims."""
    if not agent_text or not agent_text.strip():
        return []

    lines = [l.strip() for l in agent_text.splitlines()]
    claims: list[Claim] = []
    idx = 0

    for line in lines:
        # Skip empty lines and pure markdown headers
        if not line or line.startswith("#"):
            continue
        # Strip common bullet/markdown prefixes
        clean = line
        for prefix in ("- ", "* ", "• ", "– ", "1. ", "2. ", "3. "):
            if clean.startswith(prefix):
                clean = clean[len(prefix):].strip()
                break
        if not clean:
            continue
        claims.append(
            Claim(
                id=f"claim-{idx}",
                text=clean,
                claim_type=_classify(clean),
                rationale=f"Agent claimed: {clean[:80]}",
            )
        )
        idx += 1

    return claims
