# Contributing to wall-e

Thanks for wanting to help build wall-e! Here's how.

## Development setup

```bash
git clone https://github.com/Adihtya/Wall-E.git
cd Wall-E
uv sync
cp .env.example .env   # fill in your LLM key
uv run wall-e status   # should show all tools ✓
```

## Testing

```bash
uv run pytest -q
```

Every PR must keep all tests green.

## How to contribute

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-thing`
3. Make changes, add tests
4. Run `uv run pytest -q` and `uv run wall-e status`
5. Open a pull request

## Design principles

- **Local-first & private** — data stays under `~/Library/Application Support/wall-e`
- **Proof over claims** — every verdict backed by logs, exit codes, screenshots
- **Permission tiers** — 🟢 autonomous / 🟡 act+notify / 🔴 confirm-first, fully audited
- **Runs properly on a MacBook Air M5 (16GB)** — one heavy job at a time, models unload on idle
- **Never fake a pass** — if a check can't run, report "not verified"

## Code style

- Python 3.12, type hints, pydantic settings
- Rich CLI output, Typer commands
- FastAPI daemon on localhost only

## Security

See [SECURITY.md](SECURITY.md). Never commit `.env` — it's gitignored.
