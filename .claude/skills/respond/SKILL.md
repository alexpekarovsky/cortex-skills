---
name: respond
description: Endpoint response actions — isolate, quarantine, terminate, scan
---
# Respond Skill

CLI path: `python3 cortex_cli.py`

Triggers on: isolate, quarantine, block, terminate, scan, response action

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `isolate` | Isolate an endpoint | `python3 cortex_cli.py isolate --endpoint-id EP_ID --confirm` |
| `unisolate` | Remove endpoint isolation | `python3 cortex_cli.py unisolate --endpoint-id EP_ID` |
| `quarantine` | Quarantine a file | `python3 cortex_cli.py quarantine --endpoint-id EP --file-path /tmp/mal.exe --file-hash HASH --confirm` |
| `terminate` | Terminate causality chain | `python3 cortex_cli.py terminate --endpoint-id EP --causality-id CID --confirm` |
| `scan-endpoint` | Start AV scan | `python3 cortex_cli.py scan-endpoint --endpoint-id EP_ID` |
| `action-status` | Check action status | `python3 cortex_cli.py action-status --action-id ACT_ID` |

## Workflow
1. Always confirm with user before running destructive actions (isolate, quarantine, terminate)
2. Run the response command
3. Check status with `action-status --action-id ID` from the response
4. Document actions with `add-note` (from investigate skill)

## IMPORTANT
- Isolation and quarantine are disruptive — confirm before executing
- Use `action-status` to verify completion
- Output is always JSON
