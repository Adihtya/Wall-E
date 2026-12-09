"""Permission engine — Step 7.

Tiers:
- 🟢 green  — autonomous local actions (read/test/run locally)
- 🟡 yellow — act + notify (GitHub comments, drafts, lights)
- 🔴 red    — confirm-first (merge, delete, send messages, spend money)

Every 🟡/🔴 action writes an audit receipt under WALLE_HOME/audit/.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

from walle.config import ensure_walle_home


class Tier(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


@dataclass
class Action:
    """A proposed or completed tool action."""

    id: str
    ts: str
    actor: str  # user / wall-e / watcher
    tool: str
    tier: Tier
    args_redacted: dict | None = None
    result: str | None = None
    confirmed_by_user: bool = False


class PermissionEngine:
    def __init__(self, auto_approve_red: bool = False) -> None:
        self.auto_approve_red = auto_approve_red
        ensure_walle_home()
        self.audit_dir = Path(get_walle_home()) / "audit"
        self.audit_dir.mkdir(parents=True, exist_ok=True)

    def check(self, tool: str, tier: Tier, actor: str = "wall-e") -> tuple[bool, str]:
        """Return (allowed, reason). For red tiers, requires confirmation unless auto_approve_red."""
        if tier == Tier.GREEN:
            return True, "green: autonomous"
        if tier == Tier.YELLOW:
            return True, "yellow: act + notify"
        # RED
        if self.auto_approve_red:
            return True, "red: auto-approved (configured)"
        return False, "red: requires user confirmation"

    def record(self, action: Action) -> None:
        """Append-only audit receipt."""
        path = self.audit_dir / f"{action.ts}_{action.id}.jsonl"
        payload = {
            "id": action.id,
            "ts": action.ts,
            "actor": action.actor,
            "tool": action.tool,
            "tier": action.tier.value,
            "args_redacted": action.args_redacted,
            "result": action.result,
            "confirmed_by_user": action.confirmed_by_user,
        }
        path.write_text(json.dumps(payload) + "\n")

    def propose(
        self,
        tool: str,
        tier: Tier,
        actor: str,
        args_redacted: dict | None = None,
    ) -> Action:
        now = datetime.now(timezone.utc).isoformat()
        return Action(
            id=str(uuid.uuid4())[:8],
            ts=now,
            actor=actor,
            tool=tool,
            tier=tier,
            args_redacted=args_redacted,
        )

    def confirm(self, action: Action) -> None:
        """Mark a pending red action as user-confirmed (before execution)."""
        action.confirmed_by_user = True


def get_walle_home() -> Path:
    from walle.config import get_walle_home as _gwh

    return _gwh()
