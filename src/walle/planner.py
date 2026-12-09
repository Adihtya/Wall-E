"""LLM planner — Step 13.

Turns a user prompt into a strict JSON plan:
{
  "plan": [
    {"tool": "run_tests", "args": {...}, "rationale": "..."},
    ...
  ],
  "rationale": "overall reasoning"
}

Every tool is validated against the registry; unknown tools fail safe.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from walle.config import get_settings
from walle.llm import complete
from walle.redaction import redact
from walle.tool_registry import Tool, ToolTier, registry


class PlanError(Exception):
    pass


@dataclass
class PlanStep:
    tool: str
    args: dict[str, Any]
    rationale: str


@dataclass
class Plan:
    steps: list[PlanStep]
    rationale: str


_PLAN_SCHEMA_INSTRUCTION = """
You are wall-e's planner. Turn the user's request into a strict JSON plan.

Available tools (name: description [tier]):
{tools}

Rules:
- Output ONLY valid JSON, no markdown fences, no prose.
- JSON shape: {{"plan": [{{"tool": "<name>", "args": {{...}}, "rationale": "<why>"}}], "rationale": "<overall>"}}
- Only use tools listed above. Unknown tools = fail safe (empty plan).
- Green tier = safe to run autonomously. Yellow = act + notify. Red = confirm-first.
- If you cannot determine a safe plan, return {{"plan": [], "rationale": "..."}}.
"""


def _extract_json(text: str) -> dict[str, Any]:
    """Pull the first JSON object out of possibly-noisy LLM output."""
    text = text.strip()
    # strip markdown fences if present
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise PlanError(f"no JSON object in LLM output: {redact(text)}")
    return json.loads(text[start : end + 1])


async def plan(prompt: str, settings=None) -> Plan:
    """Generate a validated plan for the user prompt."""
    if settings is None:
        settings = get_settings()
    tools_desc = registry.describe_all()
    system = _PLAN_SCHEMA_INSTRUCTION.format(tools=tools_desc)
    raw = await complete(prompt, system=system, temperature=0.1, max_tokens=2048)
    data = _extract_json(raw)

    steps: list[PlanStep] = []
    for item in data.get("plan", []):
        tool_name = item.get("tool")
        if not registry.has(tool_name):
            raise PlanError(f"unknown tool in plan: {tool_name}")
        steps.append(
            PlanStep(
                tool=tool_name,
                args=item.get("args", {}) or {},
                rationale=item.get("rationale", ""),
            )
        )
    return Plan(steps=steps, rationale=data.get("rationale", ""))
