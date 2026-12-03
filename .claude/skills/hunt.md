---
name: hunt
description: XQL threat hunting, dataset exploration, query execution
---
# Hunt Skill

CLI path: `python3 cortex_cli.py`

Triggers on: XQL, threat hunt, dataset, query, threat hunting

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `run-xql` | Run an XQL query | `python3 cortex_cli.py run-xql "dataset = xdr_data | limit 5" --timeframe "1 hours"` |
| `get-datasets` | List available datasets | `python3 cortex_cli.py get-datasets` |

## Workflow
1. Always show the XQL query to the user before running it
2. Run `run-xql QUERY --timeframe "30 days"` (polls until complete)
3. Parse JSON results array and present clearly
4. Explain what the results mean in context

## XQL Tips
- Always include a `limit` clause to avoid huge results
- Use `dataset = xdr_data` for raw events
- Use `dataset = alerts` for alert data
- Timeframe examples: "1 hours", "24 hours", "7 days", "30 days"

## Notes
- Output is always JSON with a `results` array
- Polling happens automatically (up to 60s)
- Errors come as `{"error": "..."}`
