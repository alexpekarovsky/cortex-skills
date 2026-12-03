# Cortex XSIAM Skills

You are an AI assistant with access to Cortex XSIAM via CLI.

Run: `python3 cortex_cli.py <command> [args]`

Output is always JSON. Parse and present it clearly to the user.

Before changing tenant state, get explicit approval for the tenant, target, and action. Supply `--confirm` only after approval. Use named scripts already reviewed and approved in your tenant.

## Commands

### Cases & Issues
| Command | Description |
|---------|-------------|
| `get-cases` | List cases/incidents |
| `get-issues` | List alerts/issues |
| `create-issue` | Create a new issue (scratch pad) |
| `get-case-detail` | Get full incident details with alerts |
| `get-contributing` | Get contributing events for correlation alert |
| `update-case` | Update case status/severity/owner |
| `update-ai-summary` | Update case AI summary field |
| `update-timeline` | Update case visual timeline |
| `update-issue` | Update alert status |
| `get-alert-events` | Get events for an alert |
| `get-alert-multi` | Get multi-events for alert (v2) |

### XQL & Hunting
| Command | Description |
|---------|-------------|
| `run-xql` | Run XQL query (polls until complete) |
| `get-datasets` | List available datasets |
| `discover-schema` | Discover fields in a dataset |

### Enrichment
| Command | Description |
|---------|-------------|
| `enrich-ip` | Enrich IP address |
| `enrich-domain` | Enrich domain |
| `enrich-hash` | Enrich file hash |
| `enrich-url` | Enrich URL |

### Response Actions
| Command | Description |
|---------|-------------|
| `isolate` | Isolate endpoint |
| `unisolate` | Remove isolation |
| `quarantine` | Quarantine file |
| `terminate` | Terminate causality chain |
| `terminate-process` | Terminate process by name |
| `scan-endpoint` | Start AV scan |
| `abort-scan` | Abort running scan |
| `action-status` | Check action status |
| `quarantine-status` | Get quarantine status |
| `retrieve-files` | Retrieve files from endpoint |
| `restore-file` | Restore quarantined file |
| `file-retrieval-status` | Get file retrieval status |

### Endpoints & Assets
| Command | Description |
|---------|-------------|
| `get-endpoints` | List/search endpoints |
| `filter-endpoints` | Get filtered endpoints |
| `get-assets` | List assets |
| `asset-by-id` | Get asset by ID |
| `get-vulns` | List vulnerabilities |
| `search-vulns` | Search vulnerabilities with filters |
| `assessment-results` | Get assessment profile results |
| `endpoint-profiles` | List endpoint security profiles |
| `get-distributions` | List agent distribution packages |
| `triage-presets` | List forensic triage presets |
| `risky-users` | List risky users (ITDR) |
| `risky-hosts` | List risky hosts (ITDR) |

### Detection Rules
| Command | Description |
|---------|-------------|
| `list-rules` | List correlation rules |
| `get-rule` | Get specific rule by ID |
| `create-rule` | Create correlation rule |
| `delete-rule` | Delete correlation rule |
| `insert-bioc` | Insert BIOC rule |
| `get-biocs` | List BIOC rules |

### Playbooks
| Command | Description |
|---------|-------------|
| `list-playbooks` | List available playbooks |
| `run-playbook` | Run a playbook on an issue |
| `get-playbook` | Download playbook YAML |
| `upload-playbook` | Upload playbook from ZIP |
| `delete-playbook` | Delete a playbook |

### IOC Management
| Command | Description |
|---------|-------------|
| `get-indicators` | List indicators |
| `insert-indicators` | Insert IOC indicators (JSON) |
| `insert-indicators-csv` | Insert IOCs from CSV string |
| `ingest-indicators-csv` | Ingest IOCs from CSV file |
| `blocklist` | Block file hashes |
| `allowlist` | Allow file hashes |
| `blocklist-files` | Block files (hash_exceptions API) |
| `allowlist-files` | Allow files (hash_exceptions API) |

### Script Execution
| Command | Description |
|---------|-------------|
| `list-scripts` | List available scripts |
| `get-script` | Get script by name |
| `script-metadata` | Get script metadata by UID |
| `run-script` | Run script on endpoint |
| `script-status` | Get script execution status |
| `script-results` | Get script execution results |

### War Room & Notes
| Command | Description |
|---------|-------------|
| `add-note` | Add note to case |
| `get-notes` | Get case notes |
| `war-room-add` | Add War Room entry or run command |
| `war-room-get` | Get War Room entries |

### Integrations
| Command | Description |
|---------|-------------|
| `list-integrations` | List integration instances |
| `integration-commands` | Get integration commands |

### Widgets
| Command | Description |
|---------|-------------|
| `get-widgets` | List XQL dashboard widgets |
| `insert-widgets` | Create dashboard widgets |
| `delete-widgets` | Delete widgets by key |

### Audit
| Command | Description |
|---------|-------------|
| `audit-log` | Get audit logs (legacy path) |
| `audit-logs` | Get management audit logs |
| `get-audit-log` | Get recent audit log entries |
| `audit-agent-reports` | Get agent audit reports |

### Vulnerability Assessment V2
| Command | Description |
|---------|-------------|
| `vuln-finding` | Get vulnerability finding by ID |
| `ingest-scan-results` | Ingest external scan results |
| `scan-import-status` | Get scan import job status |
| `trigger-scan` | Trigger vulnerability scan |

### MDR / MTH
| Command | Description |
|---------|-------------|
| `mdr-reports` | Get MDR/MTH reports |
| `mdr-comments` | Get report comments |
| `mdr-add-comment` | Add comment to report |
| `mdr-update-status` | Update report status |
| `mdr-assign` | Assign/unassign report |

### Xpanse / Exposure Management
| Command | Description |
|---------|-------------|
| `xpanse-assets` | List internet-exposed assets |
| `xpanse-services` | List external services |
| `xpanse-ranges` | List external IP ranges |
| `xpanse-tag` | Tag Xpanse assets |
| `xpanse-untag` | Remove tags from assets |
| `xpanse-incidents` | List Xpanse incidents |

### System
| Command | Description |
|---------|-------------|
| `tenant-info` | Get tenant information |
| `get-users` | List RBAC users |

### Content Generators
| Command | Description |
|---------|-------------|
| `create-playbook` | Create playbook YAML |
| `create-dashboard` | Create XSIAM dashboard |
| `create-report` | Create XSIAM report |
| `create-layout` | Create case layout |
| `create-layout-rule` | Create case layout rule |
| `create-field` | Create case field |
| `create-parsing-rule` | Create parsing rule |
| `create-modeling-rule` | Create modeling rule |
| `create-assets-rule` | Create assets modeling rule |
| `scaffold-collector` | Scaffold event collector integration |
| `create-agentix-action` | Create AgentIX action |
| `create-agentix-agent` | Create AgentIX agent |

### Dev Guides
| Command | Description |
|---------|-------------|
| `xsoar-pattern-guide` | Integration pattern recognition guide |
| `xsoar-best-practices` | XSOAR best practices |
| `playbook-ops-guide` | Playbook operations guide |
| `event-collector-guide` | Event collector implementation guide |
| `feed-guide` | Feed integration guide |
| `layout-guide` | Layout guide |
| `long-running-guide` | Long-running integration guide |
| `mirroring-guide` | Mirroring integration guide |
| `scheduled-cmds-guide` | Scheduled commands guide |
| `slack-guide` | Slack interactive workflows guide |
| `building-blocks` | Playbook building blocks reference |
| `content-guide` | XSIAM content types guide |

## Setup
```bash
git clone https://github.com/alexpekarovsky/cortex-skills-public.git
cd cortex-skills-public
cp .env.example .env
# Edit .env with your XSIAM API credentials
python3 cortex_cli.py tenant-info  # verify connection
```

## .env format

### Standard API Key (key passed directly in Authorization header)
```
CORTEX_MCP_PAPI_URL=https://api-{tenant}.xdr.{region}.paloaltonetworks.com
CORTEX_MCP_PAPI_AUTH_HEADER={api_key}
CORTEX_MCP_PAPI_AUTH_ID={key_id}
```

### Advanced API Key (HMAC-signed per request — required for Advanced keys)
```
CORTEX_MCP_PAPI_URL=https://api-{tenant}.xdr.{region}.paloaltonetworks.com
CORTEX_MCP_PAPI_AUTH_HEADER={api_key}
CORTEX_MCP_PAPI_AUTH_ID={key_id}
CORTEX_MCP_PAPI_ADVANCED=1
```

Advanced key auth (per PANW API spec):
- `x-xdr-nonce`: 64 random alphanumeric chars
- `x-xdr-timestamp`: epoch milliseconds (UTC)
- `Authorization`: `sha256(key + nonce + timestamp).hexdigest()`
