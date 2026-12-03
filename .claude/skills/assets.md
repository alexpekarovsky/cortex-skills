---
name: assets
description: Endpoints, assets, and vulnerability management
---
# Assets Skill

CLI path: `python3 cortex_cli.py`

Triggers on: endpoint, asset, vulnerability, CVE, patch management

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `get-endpoints` | List/search endpoints | `python3 cortex_cli.py get-endpoints --hostname web01 --limit 10` |
| `get-assets` | List all assets | `python3 cortex_cli.py get-assets --limit 20` |
| `get-vulns` | List vulnerabilities | `python3 cortex_cli.py get-vulns` |
| `search-vulns` | Search vulnerabilities | `python3 cortex_cli.py search-vulns --severity CRITICAL --kev --limit 10` |

## search-vulns Filters
- `--severity CRITICAL|HIGH|MEDIUM|LOW`
- `--kev` — Known Exploited Vulnerabilities only
- `--fix-available` — Only vulns with available fix
- `--limit N` — Max results

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
