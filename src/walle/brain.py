"""Brain — Steps 13-14.

Orchestrates: deterministic router → LLM planner → validated plan.
"""

from __future__ import annotations

from typing import Any

from walle.planner import plan
from walle.router import route


async def handle(text: str) -> dict[str, Any]:
    """Route a user utterance. Returns {intent, args, plan} or a router fast-path."""
    fast = route(text)
    if fast is not None:
        intent, args = fast
        return {"intent": intent, "args": args, "source": "router", "plan": None}

    p = await plan(text)
    return {
        "intent": "llm_plan",
        "args": {},
        "source": "planner",
        "plan": {
            "rationale": p.rationale,
            "steps": [{"tool": s.tool, "args": s.args, "rationale": s.rationale} for s in p.steps],
        },
    }
