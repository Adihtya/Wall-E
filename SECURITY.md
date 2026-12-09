# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.1.0   | ✅        |

## Reporting vulnerabilities

Please email security concerns or open a private issue. Do not post secrets, tokens, or API keys in public issues.

## Secrets handling

- `.env` is gitignored — never commit it
- All logs and artifacts pass through secret redaction (`src/walle/redaction.py`)
- The daemon token is auto-generated under `WALLE_HOME` and never logged in clear text
- macOS TCC permissions (mic, accessibility, screen recording) are requested explicitly

## Permission tiers

wall-e enforces three tiers:
- 🟢 Green — autonomous local actions
- 🟡 Yellow — act + notify
- 🔴 Red — confirm-first (merge, delete, send, spend)

Every 🟡/🔴 action writes an audit receipt under `WALLE_HOME/audit/`.
