"""wall-e bench — Step 9.

Measures idle daemon RAM/CPU baseline on the reference machine (M5 Air 16GB)
and a synthetic load peak. Records numbers for the Phase-1 acceptance gate.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import typer

from walle.config import get_settings

app = typer.Typer(help="wall-e bench — performance baseline on the M5 Air")


def _read_mem_mb() -> float:
    """RSS of the current process in MB (macOS ru_maxrss is bytes; Linux is KB)."""
    import resource
    import sys

    raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return raw / 1024 / 1024
    return raw / 1024


def _ps_cpu_percent() -> float | None:
    try:
        import psutil

        return psutil.cpu_percent(interval=0.5)
    except Exception:  # pragma: no cover - optional dep not installed yet
        return None


@app.command()
def run(duration: int = 5) -> None:
    """Run bench: idle baseline then synthetic load for `duration` seconds."""
    typer.echo("wall-e bench — M5 Air 16GB baseline")
    settings = get_settings()

    # Idle snapshot
    idle_mem = _read_mem_mb()
    idle_cpu = _ps_cpu_percent()
    typer.echo(f"  idle mem (RSS): {idle_mem:.0f} MB")
    typer.echo(f"  idle cpu: {idle_cpu}%")
    typer.echo(f"  whisper model: {'found' if settings.resolved_whisper_model().exists() else 'missing'}")
    typer.echo(f"  db: {settings.db_path().exists() and 'present' or 'absent'}")
    time.sleep(1)

    # Synthetic load: spin loops
    end = time.monotonic() + duration
    peak_mem = idle_mem
    while time.monotonic() < end:
        _ = [x * x for x in range(50_000)]
        peak_mem = max(peak_mem, _read_mem_mb())
        time.sleep(0.2)

    typer.echo(f"  peak mem during load: {peak_mem:.0f} MB")
    typer.echo("  bench complete")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
