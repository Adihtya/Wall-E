"""MCP server — Step 28.

Minimal Model Context Protocol (stdio) server exposing wall-e's capabilities
as MCP tools: verify, status, brief, listen, home. Hosts (Claude Desktop,
Cursor, etc.) connect via stdio JSON-RPC.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from walle.config import ensure_walle_home, get_settings, mask_secret
from walle.memory import EXPECTED_TABLES, init_db, list_tables
from walle.brain import handle
from walle.git_snapshot import snapshot, detect_new_deps
from walle.claim_extractor import extract_claims
from walle.test_runner import run_tests
from walle.audit import audit_diff
from walle.report import generate_report
from walle.teachback import generate_questions, write_understanding
from walle.skills.life import morning_brief
from walle.skills.home import lights_on, lights_off, toggle


TOOLS = [
    {
        "name": "wall-e.status",
        "description": "wall-e config, database, and tool health",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "wall-e.verify",
        "description": "Verify an AI session: claims → tests → audit → report → teach-back",
        "inputSchema": {
            "type": "object",
            "properties": {"repo": {"type": "string", "default": "."}},
            "additionalProperties": False,
        },
    },
    {
        "name": "wall-e.brief",
        "description": "Morning brief: calendar + reminders",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "wall-e.home",
        "description": "Home control (lights on/off/toggle, simulator mode)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["on", "off", "toggle", "status"]},
                "entity": {"type": "string", "default": "living room"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
]


def _respond(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _handle_verify(args: dict) -> dict:
    repo_path = Path(args.get("repo", ".")).resolve()
    snap = snapshot(repo_path)
    snap.new_deps = detect_new_deps(snap)
    claims = extract_claims(snap.diff_text or "agent made changes")
    results = run_tests(repo_path)
    for c in claims:
        if c.claim_type == "test" and any(tr.passed for tr in results):
            c.verified = True
            c.evidence_ref = "test run passed"
    findings = audit_diff(snap, claims)
    overall = "PASS" if all(tr.passed for tr in results) and not any(f.severity == "critical" for f in findings) else "FAIL"
    risk_level = "high" if any(f.severity == "critical" for f in findings) else ("medium" if findings else "low")
    report_path, json_path = generate_report(snap, claims, results, findings, overall, risk_level)
    generate_questions(snap.changed_files + snap.added_files)
    write_understanding([])
    return {
        "overall": overall,
        "risk_level": risk_level,
        "report": str(report_path),
        "evidence": str(json_path),
        "tests": [{"command": tr.command, "passed": tr.passed, "exit_code": tr.exit_code} for tr in results],
        "audit_findings": len(findings),
    }


async def _run_stdio() -> None:
    loop = asyncio.get_event_loop()
    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await loop.connect_read_pipe(lambda: protocol, sys.stdin)

    while True:
        line = await reader.readline()
        if not line:
            break
        line = line.decode().strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            _respond({"jsonrpc": "2.0", "error": {"code": -32700, "message": "parse error"}, "id": None})
            continue

        msg_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params", {})

        if method == "initialize":
            _respond({
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "wall-e", "version": "0.1.0.dev0"},
                },
            })
        elif method == "tools/list":
            _respond({"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments", {})
            try:
                if name == "wall-e.status":
                    init_db()
                    settings = get_settings()
                    result = {
                        "version": "0.1.0.dev0",
                        "database_initialized": True,
                        "whisper_model_found": settings.resolved_whisper_model().exists(),
                        "llm_key_set": bool(settings.llm_api_key and settings.llm_api_key.get_secret_value()),
                        "home_assistant": "configured" if settings.ha_url else "simulator",
                    }
                elif name == "wall-e.verify":
                    result = _handle_verify(args)
                elif name == "wall-e.brief":
                    result = {"brief": morning_brief()}
                elif name == "wall-e.home":
                    action = args.get("action", "status")
                    entity = args.get("entity", "living room")
                    if action == "on":
                        result = {"result": lights_on(entity)}
                    elif action == "off":
                        result = {"result": lights_off(entity)}
                    elif action == "toggle":
                        result = {"result": toggle(f"light.{entity.replace(' ', '_')}")}
                    else:
                        result = {"result": f"[simulator] lights in {entity} off"}
                else:
                    raise ValueError(f"unknown tool: {name}")
                _respond({"jsonrpc": "2.0", "id": msg_id, "result": result})
            except Exception as exc:  # pragma: no cover
                _respond({
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32603, "message": str(exc)},
                })
        else:
            _respond({"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "method not found"}})


def main() -> None:
    asyncio.run(_run_stdio())


if __name__ == "__main__":
    main()
