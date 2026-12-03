# cortex-skills

**Cortex XSIAM CLI and AI skill pack** for investigating alerts, hunting, and tenant response.
No MCP server. No Docker. Just `git clone` and go.

Works with **Claude Code, Gemini CLI, OpenAI Codex, Grok**, or any AI agent that can run Bash.

```bash
python3 cortex_cli.py get-cases --limit 5
python3 cortex_cli.py run-xql "dataset = xdr_data | limit 10" --days 7
python3 cortex_cli.py get-endpoints --limit 5
```

---

## Install

```bash
git clone https://github.com/alexpekarovsky/cortex-skills-public.git
cd cortex-skills-public
cp .env.example .env
# Edit .env with your XSIAM credentials
python3 cortex_cli.py tenant-info   # verify connection
```

## Configure `.env`

Create a **Standard** API key: **XSIAM → Settings → Configurations → API Keys → New Key → Standard**

```
CORTEX_MCP_PAPI_URL=https://api-yourinstance.xdr.us.paloaltonetworks.com
CORTEX_MCP_PAPI_AUTH_HEADER=your_api_key_here
CORTEX_MCP_PAPI_AUTH_ID=your_key_id_here
CORTEX_MCP_PAPI_ADVANCED=0
```

> `ADVANCED=0` for Standard keys · `ADVANCED=1` for Advanced (HMAC) keys

---

## Use with Claude Code

Copy skills to your global folder:
```bash
cp .claude/skills/*.md ~/.claude/skills/
```

Then invoke with:

```
/investigate    → cases, issues, alerts, war room
/hunt           → XQL queries, dataset discovery
/respond        → isolate, quarantine, terminate, scan
/detect         → correlation rules CRUD
/enrich         → IP, domain, hash, URL enrichment
/assets         → endpoints, assets, vulnerabilities
/playbooks      → list and run playbooks
/ioc            → indicators, blocklist, allowlist
/xpanse         → exposure management
/system         → tenant info, users, audit log
```

Or just describe what you want:
> *"Investigate the top high-severity case and write a war room summary"*
> *"Hunt for PowerShell activity on domain controllers in the last 7 days"*
> *"Isolate endpoint DC01 and quarantine suspicious file"*

## Use with Gemini CLI

```bash
export GEMINI_SYSTEM_PROMPT="$(cat GEMINI.md)"
```

## Use with any agent

See `AGENTS.md` for the full command reference with examples.

---

## Commands

| Category | Commands |
|----------|---------|
| **Cases & Issues** | `get-cases` `get-issues` `create-issue` `update-case` `update-issue` `get-case-detail` `get-alert-events` `get-alert-multi` `get-contributing` `update-ai-summary` `update-timeline` `add-note` `get-notes` |
| **XQL / Hunting** | `run-xql` `get-datasets` `discover-schema` |
| **Enrichment** | `enrich-ip` `enrich-domain` `enrich-hash` `enrich-url` |
| **Response** | `isolate` `unisolate` `quarantine` `quarantine-status` `restore-file` `retrieve-files` `file-retrieval-status` `terminate` `terminate-process` `abort-scan` `scan-endpoint` `action-status` |
| **Endpoints & Assets** | `get-endpoints` `filter-endpoints` `endpoint-profiles` `get-assets` `asset-by-id` `get-distributions` `triage-presets` `risky-users` `risky-hosts` |
| **Vulnerabilities** | `get-vulns` `search-vulns` `vuln-finding` `trigger-scan` `ingest-scan-results` `scan-import-status` `assessment-results` |
| **Detection Rules** | `list-rules` `get-rule` `create-rule` `delete-rule` `insert-bioc` `get-biocs` |
| **Playbooks** | `list-playbooks` `get-playbook` `upload-playbook` `delete-playbook` `run-playbook` |
| **Scripts** | `list-scripts` `get-script` `script-metadata` `run-script` `script-status` `script-results` |
| **IOC / Indicators** | `get-indicators` `blocklist` `allowlist` `blocklist-files` `allowlist-files` `insert-indicators` `insert-indicators-csv` `ingest-indicators-csv` `insert-bioc` |
| **Integrations** | `list-integrations` `integration-commands` |
| **Widgets** | `get-widgets` `insert-widgets` `delete-widgets` |
| **War Room** | `war-room-add` `war-room-get` |
| **Audit & System** | `tenant-info` `get-users` `audit-log` `audit-logs` `get-audit-log` `audit-agent-reports` |
| **Xpanse** | `xpanse-assets` `xpanse-services` `xpanse-ranges` `xpanse-incidents` `xpanse-tag` `xpanse-untag` |
| **MDR / Managed Services** | `mdr-reports` `mdr-comments` `mdr-add-comment` `mdr-update-status` `mdr-assign` |
| **Content Generators** | `create-playbook` `create-dashboard` `create-report` `create-layout` `create-layout-rule` `create-field` `create-parsing-rule` `create-modeling-rule` `create-assets-rule` `scaffold-collector` `create-agentix-action` `create-agentix-agent` |
| **Dev Guides** | `xsoar-pattern-guide` `xsoar-best-practices` `playbook-ops-guide` `event-collector-guide` `feed-guide` `layout-guide` `long-running-guide` `mirroring-guide` `scheduled-cmds-guide` `slack-guide` `building-blocks` `content-guide` |

---

## Requirements

- **Python 3.10+**. Install `requirements.txt` if you use the YAML content generators.
- **Cortex XSIAM** with API access. Grant only the permissions needed for your commands.

---

## vs cortex-bot MCP

| | cortex-bot (MCP) | cortex-skills (CLI) |
|--|--|--|
| Install | Docker + MCP server | `git clone` + `.env` |
| Update | rebuild Docker | `git pull` |
| Works with | Claude Code (MCP) | Any AI agent (Bash) |
| Dependencies | Python, Docker | Python, optional PyYAML |
| Offline use | No | Yes |

---

## Security

- The CLI verifies TLS certificates and refuses redirects.
- Keep credentials in the ignored `.env` file or environment variables.
- Review the tenant, target, and effect with the operator before changing tenant state. Commands with `--confirm` require that flag after approval.

See [SECURITY.md](SECURITY.md) for reporting instructions.

## License

Apache 2.0 — see `LICENSE`

---

## Disclaimer

This is an independent, community-driven open source project. It is not affiliated with, endorsed by, or sponsored by Palo Alto Networks.

This project provides a CLI and AI skill pack that interacts with the Cortex XSIAM REST API. It does not include any Palo Alto Networks software — you must have your own licensed Cortex XSIAM tenant and API credentials.

We are grateful to the Palo Alto Networks team for building and maintaining Cortex XSIAM and its public API.

**Trademarks:** Palo Alto Networks, Cortex, XSIAM, XSOAR, and XDR are trademarks of Palo Alto Networks, Inc. All other trademarks are the property of their respective owners.
