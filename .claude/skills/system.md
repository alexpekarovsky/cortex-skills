---
name: system
description: Tenant info, RBAC users, audit logs, system administration
---
# System Skill

CLI path: `python3 cortex_cli.py`

Triggers on: tenant info, users, audit log, RBAC, system administration

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `tenant-info` | Get tenant information | `python3 cortex_cli.py tenant-info` |
| `get-users` | List RBAC users | `python3 cortex_cli.py get-users` |
| `audit-log` | Get audit management logs | `python3 cortex_cli.py audit-log --limit 20` |

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
- Use `tenant-info` to verify CLI is connected correctly
