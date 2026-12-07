---
name: detect
description: Correlation rules and detection management
---
# Detect Skill

CLI path: `python3 cortex_cli.py`

Triggers on: correlation rule, detection, XQL rule, SIEM rule

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `list-rules` | List correlation rules | `python3 cortex_cli.py list-rules --filter "powershell"` |
| `create-rule` | Create a correlation rule | `python3 cortex_cli.py create-rule --name "Rule" --xql "dataset=alerts | ..." --severity high` |
| `delete-rule` | Delete a rule by ID after operator approval | `python3 cortex_cli.py delete-rule --id RULE_ID --confirm` |

## create-rule Parameters
- `--name` — Rule name
- `--xql` — XQL query for the rule
- `--severity` — low/medium/high/critical
- `--category` — Alert category (default: Threat Intelligence)
- `--schedule` — Cron schedule (default: "0 * * * *" = hourly)

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
