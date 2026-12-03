---
name: ioc
description: IOC management — blocklist, allowlist, indicator lookup
---
# IOC Skill

CLI path: `python3 cortex_cli.py`

Triggers on: blocklist, allowlist, indicator, IOC management, hash management

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `get-indicators` | List indicators | `python3 cortex_cli.py get-indicators --type ip --value 1.2.3.4` |
| `blocklist` | Block file hashes | `python3 cortex_cli.py blocklist --hashes HASH1 HASH2` |
| `allowlist` | Allow file hashes | `python3 cortex_cli.py allowlist --hashes HASH1 HASH2` |

## get-indicators Parameters
- `--type` — ip/domain/hash/url
- `--value` — specific value to look up
- `--limit` — max results (default 50)

## Notes
- Output is always JSON
- Blocklist/allowlist accept multiple hashes in one command
- Errors come as `{"error": "..."}`
