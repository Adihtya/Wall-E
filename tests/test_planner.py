import pytest

from walle.llm import MockProvider, set_provider
from walle.planner import PlanError, plan
from walle.tool_registry import registry, Tool, Tier


def _fresh_registry():
    registry._tools.clear()


def test_planner_validates_known_tool():
    _fresh_registry()
    registry.register(Tool(name="run_tests", description="run project tests", tier=Tier.GREEN))
    set_provider(
        MockProvider(
            responses={"run_tests": '{"plan": [{"tool": "run_tests", "args": {}, "rationale": "user asked"}], "rationale": "ok"}'}
        )
    )
    import asyncio

    p = asyncio.run(plan("run the tests"))
    assert len(p.steps) == 1
    assert p.steps[0].tool == "run_tests"


def test_planner_rejects_unknown_tool():
    _fresh_registry()
    registry.register(Tool(name="run_tests", description="run project tests", tier=Tier.GREEN))
    set_provider(
        MockProvider(
            responses={
                "unknown": '{"plan": [{"tool": "nonexistent_tool", "args": {}, "rationale": "x"}], "rationale": "x"}'
            }
        )
    )
    import asyncio

    with pytest.raises(PlanError):
        asyncio.run(plan("do something weird"))
