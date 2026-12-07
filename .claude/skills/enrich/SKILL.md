---
name: enrich
description: IOC enrichment — IP, domain, hash, URL threat intelligence lookup
---
# Enrich Skill

CLI path: `python3 cortex_cli.py`

Triggers on: enrich, IOC lookup, threat intel, IP lookup, domain lookup, hash lookup

## Commands
| Command | What it does | Example |
|---------|-------------|---------|
| `enrich-ip` | Enrich an IP address | `python3 cortex_cli.py enrich-ip --ip 1.2.3.4` |
| `enrich-domain` | Enrich a domain | `python3 cortex_cli.py enrich-domain --domain evil.com` |
| `enrich-hash` | Enrich a file hash | `python3 cortex_cli.py enrich-hash --hash SHA256_HASH` |
| `enrich-url` | Enrich a URL | `python3 cortex_cli.py enrich-url --url http://evil.com/path` |

## Workflow
1. Run the appropriate enrich command
2. Parse JSON response for reputation, tags, related incidents
3. Present findings: reputation score, first/last seen, related cases

## Notes
- Output is always JSON
- Returns indicator data from XSIAM threat intelligence
- Errors come as `{"error": "..."}`
