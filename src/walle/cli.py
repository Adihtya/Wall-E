"""wall-e CLI. Binary name: `wall-e` (package: `walle`)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from walle import __version__
from walle.audit import audit_diff
from walle.claim_extractor import extract_claims
from walle.config import ensure_walle_home, get_settings, mask_secret
from walle.git_snapshot import detect_new_deps, snapshot
from walle.bench import app as bench_app
from walle.memory import EXPECTED_TABLES, init_db, list_tables
from walle.redaction import redact
from walle.report import generate_report
from walle.teachback import generate_questions, write_understanding
from walle.test_runner import run_tests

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
def daemon(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Run the wall-e daemon (localhost only)."""
    import uvicorn

    from walle.daemon import create_app

    app_obj = create_app()
    uvicorn.run(app_obj, host=host, port=port)


if __name__ == "__main__":
    app()
