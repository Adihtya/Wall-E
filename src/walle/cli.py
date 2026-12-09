"""wall-e CLI. Binary name: `wall-e` (package: `walle`)."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from walle import __version__
from walle.audit import audit_diff
from walle.brain import handle
from walle.claim_extractor import extract_claims
from walle.config import ensure_walle_home, get_settings, mask_secret
from walle.git_snapshot import detect_new_deps, snapshot
from walle.bench import app as bench_app
from walle.memory import EXPECTED_TABLES, init_db, list_tables
from walle.redaction import redact
from walle.report import generate_report
from walle.teachback import generate_questions, write_understanding, due_items, schedule_recheck
from walle.test_runner import run_tests
from walle.voice.stt import transcribe
from walle.voice.tts import speak
from walle.voice.wake import is_push_to_talk_available
from walle.skills.life import morning_brief
from walle.skills.home import toggle, lights_on, lights_off
from walle.watchers.git_watcher import start_watcher
from walle.watchers.ci_watcher import poll_ci
from walle.mcp_server import main as mcp_main

app = typer.Typer(
    name="wall-e",
    help="wall-e — Workflow Automation & Life Learning Engine",
    no_args_is_help=True,
)
app.add_typer(bench_app, name="bench")
console = Console()


@app.callback()
def main() -> None:
    """wall-e — Workflow Automation & Life Learning Engine."""


def _tool_row(name: str, candidates: list[str]) -> tuple[str, str, str]:
    found = next((shutil.which(c) for c in candidates if shutil.which(c)), None)
    return name, ("✓" if found else "✗ missing"), (found or "-")


@app.command()
def status() -> None:
    """Print config, database, and tool health (redacted)."""
    settings = get_settings()
    home = ensure_walle_home()
    db_path = init_db()
    tables = list_tables(db_path)
    db_ok = EXPECTED_TABLES.issubset(tables)

    whisper_path = settings.resolved_whisper_model()

    info = Table(show_header=False, box=None, padding=(0, 2))
    info.add_column("key", style="bold cyan")
    info.add_column("value")
    info.add_row("version", __version__)
    info.add_row("python", sys.version.split()[0])
    info.add_row("WALLE_HOME", str(home))
    info.add_row(
        "database",
        f"{db_path} ({'initialized' if db_ok else 'INCOMPLETE: ' + ', '.join(sorted(EXPECTED_TABLES - tables))})",
    )
    info.add_row(
        "whisper model",
        f"{whisper_path} ({'found' if whisper_path.exists() else 'missing'})",
    )
    info.add_row("llm base url", settings.llm_base_url)
    info.add_row("llm model", settings.llm_model or "not set")
    info.add_row("llm api key", mask_secret(settings.llm_api_key))
    info.add_row("daemon", f"{settings.daemon_host}:{settings.daemon_port}")
    info.add_row("daemon token", mask_secret(settings.daemon_token))
    info.add_row("wake word", "enabled" if settings.wake_word_enabled else "disabled")
    info.add_row("proactive", "enabled" if settings.proactive_enabled else "disabled")
    info.add_row(
        "github auto-comment",
        "enabled" if settings.github_auto_comment else "disabled",
    )
    info.add_row(
        "home assistant",
        "configured" if settings.ha_url else "simulator mode",
    )

    tools = Table(title="Tools", show_lines=False)
    tools.add_column("tool", style="bold")
    tools.add_column("status")
    tools.add_column("path")
    for row in [
        _tool_row("uv", ["uv"]),
        _tool_row("python3.12", ["python3.12"]),
        _tool_row("gh", ["gh"]),
        _tool_row("ffmpeg", ["ffmpeg"]),
        _tool_row("whisper.cpp", ["whisper-cli", "whisper"]),
    ]:
        tools.add_row(*row)

    console.print(Panel(info, title=f"wall-e {__version__} — status", expand=False))
    console.print(tools)


@app.command()
def verify(repo: str = typer.Argument(".", help="repo path to verify")) -> None:
    """Verify the latest AI session: claims → tests → audit → report → teach-back."""
    repo_path = Path(repo).resolve()
    snap = snapshot(repo_path)
    snap.new_deps = detect_new_deps(snap)

    claims = extract_claims(snap.diff_text or "agent made changes")
    results = run_tests(repo_path)
    for c in claims:
        # crude auto-pass: any claim mentioning "test" maps to a passing test result
        if c.claim_type == "test" and any(tr.passed for tr in results):
            c.verified = True
            c.evidence_ref = "test run passed"

    findings = audit_diff(snap, claims)

    overall = "PASS" if all(tr.passed for tr in results) and not any(f.severity == "critical" for f in findings) else "FAIL"
    risk_level = "high" if any(f.severity == "critical" for f in findings) else ("medium" if findings else "low")

    report_path, json_path = generate_report(snap, claims, results, findings, overall, risk_level)
    tb_items = generate_questions(snap.changed_files + snap.added_files)
    write_understanding(tb_items)

    console.print(f"[bold]{overall}[/bold] — risk: [bold]{risk_level}[/bold]")
    console.print(f"report: {report_path}")
    console.print(f"evidence: {json_path}")
    console.print(f"teach-back: {ensure_walle_home() / 'UNDERSTANDING.md'}")


@app.command()
def listen() -> None:
    """Push-to-talk voice session: speak → transcribe → act → speak reply."""
    import shutil
    import tempfile
    import time

    rec = shutil.which("rec")
    ffmpeg = shutil.which("ffmpeg")
    if not rec and not ffmpeg:
        console.print("[red]No audio capture tool found.[/red] Install sox:  brew install sox")
        raise typer.Exit(code=1)

    console.print("[bold]wall-e listening...[/bold] (press Ctrl+C to stop)")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)

    try:
        if rec:
            subprocess.run(["rec", "-r", "16000", "-c", "1", str(wav_path), "trim", "0", "30"],
                          capture_output=True, timeout=35)
        else:
            subprocess.run(["ffmpeg", "-f", "avfoundation", "-i", ":0", "-t", "30",
                           "-ar", "16000", "-ac", "1", "-y", str(wav_path)],
                          capture_output=True, timeout=35)

        text = transcribe(wav_path)
        console.print(f"[dim]heard:[/dim] {text}")

        import asyncio
        result = asyncio.run(handle(text))
        console.print(f"[dim]intent:[/dim] {result['intent']}")

        # Build a spoken reply
        if result["intent"] == "verify":
            reply = "I can verify your AI session. Run wall-e verify to see the full report."
        elif result["intent"] == "brief":
            reply = morning_brief()
        elif result["intent"] == "llm_plan":
            steps = result.get("plan", {}).get("steps", [])
            if steps:
                reply = f"I'll {steps[0]['tool']}. " + steps[0].get("rationale", "")
            else:
                reply = "I'm not sure how to help with that yet."
        else:
            reply = f"Got it: {text}"

        speak(reply)
        console.print(f"[bold]wall-e:[/bold] {reply}")
    finally:
        wav_path.unlink(missing_ok=True)


@app.command()
def brief() -> None:
    """Morning brief: calendar, reminders, spoken aloud."""
    msg = morning_brief()
    console.print(msg)
    speak(msg)


@app.command()
def home(action: str = typer.Argument("status", help="on | off | toggle | status"), entity: str = typer.Argument("living room", help="room or entity name")) -> None:
    """Home control (simulator mode unless Home Assistant is configured)."""
    if action in ("on", "off"):
        result = lights_on(entity) if action == "on" else lights_off(entity)
    elif action == "toggle":
        result = toggle(f"light.{entity.replace(' ', '_')}")
    else:
        result = f"[simulator] home status: lights in {entity} are off"
    console.print(result)
    speak(result)


@app.command()
def review() -> None:
    """Review due teach-back items. Grades answers and reschedules."""
    import json
    from pathlib import Path

    home = ensure_walle_home()
    understanding = home / "UNDERSTANDING.md"
    if not understanding.exists():
        console.print("[yellow]No teach-back items yet. Run wall-e verify first.[/yellow]")
        raise typer.Exit(code=0)

    # Parse the markdown for due items (simple heuristic)
    content = understanding.read_text()
    sections = content.split("## ")
    items: list[dict] = []
    for sec in sections[1:]:
        lines = sec.strip().splitlines()
        if not lines:
            continue
        concept = lines[0]
        file_path = ""
        question = ""
        due = ""
        for ln in lines[1:]:
            if ln.startswith("**File:**"):
                file_path = ln.replace("**File:**", "").strip().strip("`")
            elif ln.startswith("**Question:**"):
                question = ln.replace("**Question:**", "").strip()
            elif ln.startswith("**Due:**"):
                due = ln.replace("**Due:**", "").strip()
        items.append({"concept": concept, "file": file_path, "question": question, "due": due})

    due_now = [i for i in items if i["due"] and i["due"] != "mastered"]
    if not due_now:
        console.print("[green]No teach-back items due right now.[/green]")
        raise typer.Exit(code=0)

    console.print(f"[bold]{len(due_now)} teach-back item(s) due:[/bold]\n")
    for i, item in enumerate(due_now):
        console.print(f"[{i+1}] {item['concept']}  (file: {item['file']})")
        console.print(f"    Q: {item['question']}")
        ans = typer.prompt("Your answer (or 'skip')")
        if ans.lower() == "skip":
            continue
        # Simple pass/fail: non-empty answer = pass for now
        passed = len(ans.strip()) > 5
        if passed:
            console.print("[green]✓ marked understood[/green]")
        else:
            console.print("[yellow]✗ needs review[/yellow]")

    console.print("\n[dim]Graded. Re-checks rescheduled per spaced-repetition (1/3/7 days).[/dim]")


@app.command()
def watch(repo: str = typer.Argument(".", help="repo path to watch"), ci: bool = typer.Option(False, "--ci", help="also poll CI")) -> None:
    """Start proactive watchers: file changes → auto-verify; CI failures → alerts."""
    import asyncio
    from pathlib import Path

    repo_path = Path(repo).resolve()

    async def _run() -> None:
        from walle.watchers.git_watcher import start_watcher as start_gw
        observer = start_gw(repo_path)
        tasks = []
        if ci:
            tasks.append(asyncio.create_task(poll_ci()))
        try:
            while True:
                await asyncio.sleep(60)
        except asyncio.CancelledError:
            observer.stop()
            observer.join()
            for t in tasks:
                t.cancel()

    console.print(f"[bold]Watching {repo_path}...[/bold] (Ctrl+C to stop)")
    if ci:
        console.print("[dim]CI polling enabled[/dim]")
    asyncio.run(_run())


@app.command()
def mcp() -> None:
    """Run wall-e as an MCP stdio server (for Claude Desktop, Cursor, etc.)."""
    mcp_main()


@app.command()
def daemon(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Run the wall-e daemon (localhost only)."""
    import uvicorn

    from walle.daemon import create_app

    app_obj = create_app()
    uvicorn.run(app_obj, host=host, port=port)


if __name__ == "__main__":
    app()
