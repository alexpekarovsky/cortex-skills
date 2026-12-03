---
name: xpanse
description: Xpanse exposure management — internet-exposed assets, attack surface
---
# Xpanse Skill

CLI path: `python3 cortex_cli.py`

Triggers on: xpanse, exposure, attack surface, internet-exposed asset, ASM, external asset

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `xpanse-assets` | List internet-exposed assets | `python3 cortex_cli.py xpanse-assets --limit 10` |
| `xpanse-services` | List external services | `python3 cortex_cli.py xpanse-services --limit 10` |
| `xpanse-ranges` | List external IP ranges | `python3 cortex_cli.py xpanse-ranges` |
| `xpanse-tag` | Tag assets | `python3 cortex_cli.py xpanse-tag --asset-ids ID1 ID2 --tags "critical" "production"` |
| `xpanse-untag` | Remove tags | `python3 cortex_cli.py xpanse-untag --asset-ids ID1 --tags "old-tag"` |
| `xpanse-incidents` | List Xpanse incidents | `python3 cortex_cli.py xpanse-incidents --limit 10` |

## Workflow
1. Run `xpanse-assets` to see internet-exposed attack surface
2. Run `xpanse-services` to see exposed services
3. Tag critical assets with `xpanse-tag`
4. Review `xpanse-incidents` for active exposure issues

## Notes
- Output is always JSON
- Errors come as `{"error": "..."}`
