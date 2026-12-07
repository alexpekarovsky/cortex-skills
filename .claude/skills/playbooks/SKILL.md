---
name: playbooks
description: SOAR playbook listing and execution
---
# Playbooks Skill

CLI path: `python3 cortex_cli.py`

Triggers on: playbook, run playbook, automation, SOAR

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `list-playbooks` | List all playbooks | `python3 cortex_cli.py list-playbooks` |
| `run-playbook` | Run a playbook | `python3 cortex_cli.py run-playbook --playbook-id PB_ID --issue-id ISSUE_ID --confirm` |

## Workflow
1. Run `list-playbooks` to see available playbooks
2. Find the playbook ID and issue ID
3. Get the operator’s approval for the named playbook and case, then run `run-playbook --playbook-id PB_ID --issue-id ISSUE_ID --confirm`
4. Check issue war room for execution status

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
