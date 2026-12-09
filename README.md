# wall-e

**W.A.L.L.E.** — *Workflow Automation & Life Learning Engine*

> Acts everywhere. Proves everything.

wall-e is a local, Jarvis-style assistant for macOS (Apple Silicon) that automates
your coding workflow, desktop, life and home — and **verifies AI coding agents'
work with evidence** instead of trusting "done, tests pass".

## Status

🚧 Under construction (30-day build). Current milestone: core foundation.

## Quickstart (dev)

Requires: Python 3.12+, [uv](https://docs.astral.sh/uv/), `gh`, `ffmpeg`, whisper.cpp.

```bash
uv sync
cp .env.example .env   # fill in your LLM key
uv run wall-e status
```

## Commands

| Command | Purpose |
|---|---|
| `wall-e status` | Config, tools, and database health |

More commands (`verify`, `brief`, `listen`, `doctor`, `bench`) land per phase.

## Design principles

- **Local-first & private** — data under `~/Library/Application Support/wall-e`
- **Proof over claims** — every verdict backed by logs, exit codes, screenshots
- **Permission tiers** — 🟢 autonomous / 🟡 act+notify / 🔴 confirm-first, fully audited
- **Runs properly on a MacBook Air M5 (16GB)** — one heavy job at a time, models unload on idle

License: MIT
