---
name: investigate
description: XSIAM case investigation, alert triage, war room
---
# Investigate Skill

CLI path: `python3 cortex_cli.py`

Triggers on: case investigation, alert triage, war room, incident response

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `get-cases` | List cases/incidents | `python3 cortex_cli.py get-cases --limit 10 --status new` |
| `get-issues` | List alerts/issues | `python3 cortex_cli.py get-issues --limit 10 --severity high` |
| `get-alert-events` | Get events for an alert | `python3 cortex_cli.py get-alert-events --id ALERT_ID` |
| `update-issue` | Update alert status | `python3 cortex_cli.py update-issue --id ID --status resolved` |
| `add-note` | Add war room note | `python3 cortex_cli.py add-note --case-id ID --note "Found IOC"` |
| `get-notes` | Read war room notes | `python3 cortex_cli.py get-notes --case-id ID` |

## Workflow
1. Run `get-cases` to list open cases
2. Run `get-issues` to see related alerts
3. Run `get-alert-events --id ID` for alert details
4. Add notes with `add-note` to document findings
5. Close with `update-issue --status resolved`

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
- Cases = incidents (user-facing), Issues = alerts (API term)
