---
name: wall-e
description: >
  wall-e is a local Jarvis-style assistant for macOS (Apple Silicon).
  Use it to verify AI coding-agent work with evidence, run tests and
  browser checks, brief the user, and perform permission-tiered
  desktop/life/home automations. Invoke when the user says
  "wall-e, verify...", "brief me", or after an AI coding session ends.
---

# wall-e

Local daemon + CLI. Core commands:

- `wall-e status` — config, tools, and database health
- `wall-e verify` — audit the latest AI session (claims vs tests vs diff vs browser)
- `wall-e brief` — morning brief (calendar, CI, PRs)
- `wall-e listen` — push-to-talk voice session
- `wall-e doctor` — check macOS permissions & tools
- `wall-e bench` — M5 Air 16GB performance check

## Rules

1. Never claim a fix/verify passed without evidence (logs, exit codes, screenshots)
2. Green actions (read/test/run locally) proceed autonomously
3. Yellow actions (GitHub comments, drafts) act + notify
4. Red actions (merge, delete, send, spend) require explicit user confirmation
5. Never auto-merge. Never auto-post to socials in v1 — drafts only
6. If a check cannot run, report "not verified" — never fake a pass
7. Keep runs within the M5 Air budget: one heavy job at a time, models unload on idle

## Verify workflow

Capture claim → snapshot diff → run tests → audit diff-vs-claim →
Playwright smoke (if UI touched) → verdict table → teach-back questions.
