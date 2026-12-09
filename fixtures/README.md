# Fixtures

Seeded demo repos for `wall-e verify` (populated in Phase 8):

- `clean-pass/` — a healthy project: agent claims are true, tests pass
- `lying-agent/` — agent claims "tests pass" but they fail; wall-e must catch it
- `broken-ui/` — UI regression only browser checks can catch

Each fixture gets its own README, code, and claim script when built.
