# wall-e

**W.A.L.L.E.** — *Workflow Automation & Life Learning Engine*

> Acts everywhere. Proves everything.

wall-e is a local, Jarvis-style assistant for macOS (Apple Silicon) that automates
your coding workflow, desktop, life and home — and **verifies AI coding agents'
work with evidence** instead of trusting "done, tests pass".

## Status

v0.1.0 — core foundation complete.

## Quickstart

Requires: macOS, Python 3.12+, [uv](https://docs.astral.sh/uv/), `gh`, `ffmpeg`, whisper.cpp.

```bash
git clone https://github.com/Adihtya/Wall-E.git
cd Wall-E
uv sync
cp .env.example .env        # fill in your LLM key (optional — demo mode works without)
uv run wall-e status        # verify all tools ✓
```

## Commands

| Command | Purpose |
|---|---|
| `wall-e status` | Config, database, and tool health (redacted) |
| `wall-e verify [repo]` | Verify an AI session: claims → tests → audit → report → teach-back |
| `wall-e listen` | Push-to-talk voice: speak → transcribe → act → speak reply |
| `wall-e brief` | Morning brief: calendar + reminders, spoken aloud |
| `wall-e review` | Grade due teach-back items (spaced repetition 1/3/7 days) |
| `wall-e watch [repo] [--ci]` | Proactive watchers: file changes → auto-verify; CI failures → alerts |
| `wall-e home [on\|off\|toggle\|status] [room]` | Home control (simulator mode unless Home Assistant configured) |
| `wall-e bench [--duration N]` | M5 Air 16GB performance baseline |
| `wall-e daemon [--host H] [--port P]` | Run localhost FastAPI daemon (/health, /status, /ask) |
| `wall-e mcp` | Run as MCP stdio server (Claude Desktop, Cursor, etc.) |

## Design principles

- **Local-first & private** — data under `~/Library/Application Support/wall-e`
- **Proof over claims** — every verdict backed by logs, exit codes, screenshots
- **Permission tiers** — 🟢 autonomous / 🟡 act+notify / 🔴 confirm-first, fully audited
- **Runs properly on a MacBook Air M5 (16GB)** — one heavy job at a time, models unload on idle
- **Never fake a pass** — if a check can't run, report "not verified"

## Native shell

`shell/WallE.swift` — menu-bar app with Accessibility clicking/typing, talks to the
wall-e daemon via localhost HTTP.

```bash
cd shell && bash build.sh
```

## License

MIT. See [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).
