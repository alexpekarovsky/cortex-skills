#!/usr/bin/env python3
"""Command-line tools for Cortex XSIAM."""
import os
import sys
import json
import time
import ssl
import secrets
import string
import datetime
import hashlib
import io
import zipfile
import urllib.request
import urllib.parse
import urllib.error
import argparse
from pathlib import Path

# Load .env from script directory if present
_env = Path(__file__).parent / ".env"
if _env.exists():
    for _line in _env.read_text().splitlines():
        _line = _line.strip()
        if "=" in _line and not _line.startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

try:
    BASE = os.environ["CORTEX_MCP_PAPI_URL"].rstrip("/")
    AUTH_HEADER = os.environ["CORTEX_MCP_PAPI_AUTH_HEADER"]
    AUTH_ID = str(os.environ["CORTEX_MCP_PAPI_AUTH_ID"])
except KeyError as e:
    sys.exit(f"Missing env var: {e}. Set CORTEX_MCP_PAPI_URL, CORTEX_MCP_PAPI_AUTH_HEADER, CORTEX_MCP_PAPI_AUTH_ID")

# Advanced API key support: set CORTEX_MCP_PAPI_ADVANCED=1 or auto-detect
_USE_ADVANCED = os.environ.get("CORTEX_MCP_PAPI_ADVANCED", "").strip() in ("1", "true", "yes")

try:
    _base_url = urllib.parse.urlsplit(BASE)
    if (_base_url.scheme != "https" or not _base_url.hostname
            or _base_url.username is not None or _base_url.query or _base_url.fragment):
        raise ValueError
except ValueError:
    sys.exit("CORTEX_MCP_PAPI_URL must be an HTTPS tenant URL without credentials, query or fragment")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_API_OPENER = urllib.request.build_opener(
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
    _NoRedirect(),
)

_NONCE_CHARS = string.ascii_letters + string.digits

MCP_SRC = os.environ.get("CORTEX_MCP_SRC", "./cortex_mcp_src")
MCP_COMPONENTS = os.environ.get("CORTEX_MCP_COMPONENTS",
                                "./cortex_mcp_components")


def _build_headers():
    """Build auth headers, supporting both Standard and Advanced API keys."""
    if _USE_ADVANCED:
        nonce = "".join(secrets.choice(_NONCE_CHARS) for _ in range(64))
        timestamp = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp()) * 1000)
        auth = hashlib.sha256(f"{AUTH_HEADER}{nonce}{timestamp}".encode()).hexdigest()
        return {
            "Authorization": auth,
            "x-xdr-auth-id": AUTH_ID,
            "x-xdr-nonce": nonce,
            "x-xdr-timestamp": timestamp,
            "Content-Type": "application/json",
        }
    return {
        "Authorization": AUTH_HEADER,
        "x-xdr-auth-id": AUTH_ID,
        "Content-Type": "application/json",
    }


def api(path, data=None, method="POST"):
    url = BASE + path
    payload = json.dumps(data if data is not None else {}).encode()
    req = urllib.request.Request(
        url,
        data=payload,
        headers=_build_headers(),
        method=method,
    )
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            raw = resp.read()
            if not raw:
                return {"success": True, "http_status": resp.status}
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:2000]
        # 204 No Content = success with no body
        if e.code == 204:
            return {"success": True, "http_status": 204}
        # Some endpoints return 404 for "empty result" — parse JSON if possible
        try:
            parsed = json.loads(body)
            # "No asset found" / "No data" are valid empty results, not errors
            extra = parsed.get("reply", {}).get("err_extra", "") if isinstance(parsed.get("reply"), dict) else ""
            if any(msg in extra for msg in ["No asset found", "No data", "not found"]):
                return {"reply": {"total_count": 0, "data": [], "note": extra}}
            return {"http_error": e.code, "reason": e.reason, "body": body}
        except Exception:
            return {"http_error": e.code, "reason": e.reason, "body": body}
    except json.JSONDecodeError:
        return {"success": True, "http_status": "ok", "note": "empty response"}
    except Exception as e:
        return {"error": str(e)}


def api_binary(path, data=None, method="POST"):
    """Like api() but returns raw bytes (for ZIP responses)."""
    url = BASE + path
    payload = json.dumps(data if data is not None else {}).encode()
    req = urllib.request.Request(
        url,
        data=payload,
        headers=_build_headers(),
        method=method,
    )
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            return resp.read(), resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return None, e.read().decode(errors="replace")[:2000]
    except Exception as e:
        return None, str(e)


def out(data):
    print(json.dumps(data, indent=2, default=str))


def _load_guide_constant(module_name, const_name):
    """Import a string constant from an MCP Python module, with inline fallback."""
    try:
        for p in [MCP_SRC, MCP_COMPONENTS]:
            if p not in sys.path:
                sys.path.insert(0, p)
        import importlib
        mod = importlib.import_module(module_name)
        return getattr(mod, const_name)
    except Exception:
        return _INLINE_GUIDES.get(const_name,
            f"# Guide: {const_name}\nSee full documentation at: https://cortex-docs.paloaltonetworks.com")

# Inline fallback guides for standalone usage (no cortex-mcp dependency)
_INLINE_GUIDES = {
    "PLAYBOOK_BUILDING_BLOCKS": """# XSOAR/XSIAM Playbook Building Blocks
See full guide: https://xsoar.pan.dev/docs/playbooks/playbooks-overview

## Key task types
- regular: run a script or command
- condition: branch based on output
- collection: get user input
- playbook: call a sub-playbook
- title: section header

## Common commands
- Builtin|||setIssue  — update issue fields
- Builtin|||closeInvestigation  — close the investigation
- |||xdr-xql-generic-query  — run XQL query
- |||core-isolate-endpoint  — isolate endpoint
""",
    "XSIAM_CONTENT_GUIDE": """# XSIAM Content Guide
See full guide: https://cortex-docs.paloaltonetworks.com

## Content types
- Playbooks: YAML-based automation workflows
- Correlation Rules: XQL-based detection rules
- Dashboards: Visualization widgets
- Layouts: Case/Issue UI customization
- Parsing Rules: Log parsing for custom datasets
- Modeling Rules: Data transformation rules
""",
}


# ─── Cases & Issues (existing + new) ─────────────────────────────────────────

def cmd_get_cases(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--status", default=None)
    ns = p.parse_args(args)
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if ns.status:
        body["request_data"]["filters"] = [{"field": "status", "operator": "eq", "value": ns.status}]
    out(api("/public_api/v1/incidents/get_incidents/", body))


def cmd_get_issues(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--severity", default=None)
    ns = p.parse_args(args)
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if ns.severity:
        body["request_data"]["filters"] = [{"field": "severity", "operator": "eq", "value": ns.severity}]
    out(api("/public_api/v1/issue/search/", body))


def cmd_update_issue(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Numeric alert/issue ID")
    p.add_argument("--status", default=None, help="New, In Progress, Resolved")
    p.add_argument("--severity", default=None, help="INFO, LOW, MEDIUM, HIGH, CRITICAL")
    p.add_argument("--comment", default=None, help="Resolution comment")
    ns = p.parse_args(args)
    update_data = {}
    if ns.status:
        update_data["status"] = ns.status
    if ns.severity:
        update_data["severity"] = ns.severity
    if ns.comment:
        update_data["status_resolution_comment"] = ns.comment
    # API returns 204 No Content on success (no JSON body)
    result = api(f"/public_api/v1/issue/{ns.id}",
                 {"request_data": {"update_data": update_data}})
    if "http_error" not in result and "error" not in result:
        out({"success": True, "issue_id": ns.id, "updates": update_data, "response": result})
    elif result.get("http_error") == 204 or not result:
        out({"success": True, "issue_id": ns.id, "updates": update_data})
    else:
        out(result)


def cmd_get_alert_events(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True)
    ns = p.parse_args(args)
    # v2 endpoint works; v1 returns 500 on this tenant
    out(api("/public_api/v2/alerts/get_alerts_multi_events",
            {"request_data": {"alert_id": ns.id, "filter_alert_fields": False}}))


def cmd_create_issue(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", default=None)
    p.add_argument("--severity", default="MEDIUM")
    p.add_argument("--domain", default="SECURITY")
    p.add_argument("--description", default=None)
    ns = p.parse_args(args)
    ts = int(time.time() * 1000)
    issue = {
        "name": ns.name or f"AI Workspace - {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "description": ns.description or "Scratch pad issue for AI-driven automation",
        "observation_time": ts,
        "issue_domain": ns.domain.upper(),
        "category": "THREAT_INTELLIGENCE",
        "severity": ns.severity.upper(),
        "tags": "ai-workspace,scratch-pad",
        "is_excluded": False,
        "is_starred": False,
    }
    out(api("/public_api/v1/issue", {"request_data": {"issue": issue}}))


def cmd_get_case_detail(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Incident/case ID")
    p.add_argument("--alerts-limit", type=int, default=100)
    ns = p.parse_args(args)
    out(api("/public_api/v1/incidents/get_incident_extra_data/",
            {"request_data": {"incident_id": ns.id, "alerts_limit": ns.alerts_limit}}))


def cmd_get_contributing(args):
    p = argparse.ArgumentParser()
    p.add_argument("--alert-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/alerts/get_contributing_event/",
            {"request_data": {"alert_id": ns.alert_id}}))


def cmd_update_case(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Incident ID")
    p.add_argument("--status", default=None)
    p.add_argument("--severity", default=None)
    p.add_argument("--owner", default=None)
    p.add_argument("--comment", default=None)
    ns = p.parse_args(args)
    update = {}
    if ns.status:
        update["status"] = ns.status
    if ns.severity:
        update["severity"] = ns.severity
    if ns.owner:
        update["assigned_user_mail"] = ns.owner
    if ns.comment:
        update["add_comment"] = ns.comment
    out(api("/public_api/v1/incidents/update_incident/",
            {"request_data": {"incident_id": ns.id, "update_data": update}}))


def cmd_update_ai_summary(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Incident ID")
    p.add_argument("--summary", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/incidents/update_incident/",
            {"request_data": {"incident_id": ns.id, "update_data": {"aisummary": ns.summary}}}))


def cmd_update_timeline(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Incident ID")
    p.add_argument("--timeline", required=True, help="HTML timeline content")
    ns = p.parse_args(args)
    out(api("/public_api/v1/incidents/update_incident/",
            {"request_data": {"incident_id": ns.id, "update_data": {"visualstoryline": ns.timeline}}}))


def cmd_get_alert_multi(args):
    p = argparse.ArgumentParser()
    p.add_argument("--alert-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v2/alerts/get_alerts_multi_events",
            {"request_data": {"alert_id": ns.alert_id, "filter_alert_fields": False}}))


# ─── XQL / Threat Hunting ─────────────────────────────────────────────────────

def cmd_run_xql(args):
    p = argparse.ArgumentParser()
    p.add_argument("query")
    p.add_argument("--days", type=int, default=30, help="Timeframe in days")
    ns = p.parse_args(args)
    timeframe_ms = ns.days * 24 * 60 * 60 * 1000
    r = api("/public_api/v1/xql/start_xql_query/",
            {"request_data": {"query": ns.query, "timeframe": {"relativeTime": timeframe_ms}}})
    # reply is the execution_id string
    exec_id = r.get("reply") if isinstance(r, dict) else None
    if not exec_id or not isinstance(exec_id, str):
        out({"error": "no execution_id", "response": r})
        return
    for i in range(30):
        time.sleep(2)
        result = api("/public_api/v1/xql/get_query_results/",
                     {"request_data": {"query_id": exec_id, "format": "json",
                                       "pending_result": i >= 10}})
        reply = result.get("reply", {}) if isinstance(result, dict) else {}
        status = reply.get("status") if isinstance(reply, dict) else None
        if status == "SUCCESS":
            out(reply.get("results", reply))
            return
        if status in ("FAIL", "CANCELED"):
            out({"error": status, "reply": reply})
            return
        # partial results available
        if status == "PENDING" and i >= 10:
            rows = reply.get("results", {}).get("data", []) if isinstance(reply, dict) else []
            if rows:
                out({"status": "PARTIAL", "results": rows, "note": "query still running"})
                return
    out({"status": "PENDING", "query_id": exec_id, "note": "query started but still running — use query_id to poll manually"})


def cmd_get_datasets(args):
    out(api("/public_api/v1/xql/get_datasets/", {"request_data": {}}))


def cmd_discover_schema(args):
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", required=True, help="Dataset name")
    ns = p.parse_args(args)
    import re as _re
    if not _re.match(r'^[A-Za-z0-9_]+$', ns.dataset):
        out({"error": f"Invalid dataset name '{ns.dataset}': only letters, digits and _ allowed"}); return
    query = f"dataset = {ns.dataset} | limit 1"
    r = api("/public_api/v1/xql/start_xql_query/",
            {"request_data": {"query": query, "timeframe": {"relativeTime": 2592000000}}})
    query_id = r.get("reply") if isinstance(r, dict) else None
    if not query_id or not isinstance(query_id, str):
        out({"error": "no query_id", "response": r})
        return
    for i in range(15):
        time.sleep(2)
        result = api("/public_api/v1/xql/get_query_results/",
                     {"request_data": {"query_id": query_id, "format": "json",
                                       "pending_result": i >= 8}})
        reply = result.get("reply", {}) if isinstance(result, dict) else {}
        status = reply.get("status") if isinstance(reply, dict) else None
        if status == "SUCCESS":
            rows = reply.get("results", {}).get("data", [])
            if rows:
                out({"dataset": ns.dataset, "fields": list(rows[0].keys()), "sample": rows[0]})
            else:
                out({"dataset": ns.dataset, "fields": [], "note": "No data in dataset"})
            return
        if status in ("FAIL", "CANCELED"):
            out({"error": status, "reply": reply})
            return
    out({"dataset": ns.dataset, "status": "PENDING", "query_id": query_id,
         "note": "query started — XQL execution may be limited on this tenant"})


# ─── Enrichment ───────────────────────────────────────────────────────────────

def _enrich(value):
    out(api("/public_api/v1/indicators/get",
            {"request_data": {"search_from": 0, "search_to": 1,
                              "filters": [{"field": "indicator", "operator": "eq", "value": value}]}}))


def cmd_enrich_ip(args):
    p = argparse.ArgumentParser()
    p.add_argument("--ip", required=True)
    _enrich(p.parse_args(args).ip)


def cmd_enrich_domain(args):
    p = argparse.ArgumentParser()
    p.add_argument("--domain", required=True)
    _enrich(p.parse_args(args).domain)


def cmd_enrich_hash(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hash", required=True)
    _enrich(p.parse_args(args).hash)


def cmd_enrich_url(args):
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    _enrich(p.parse_args(args).url)


# ─── Response Actions ─────────────────────────────────────────────────────────

def cmd_isolate(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/isolate/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}]}}))


def cmd_unisolate(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/unisolate/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}]}}))


def cmd_quarantine(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--file-path", required=True)
    p.add_argument("--file-hash", required=True)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/quarantine/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}],
                              "file_path": ns.file_path, "file_hash": ns.file_hash}}))


def cmd_terminate(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--causality-id", required=True)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/terminate_causality/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}],
                              "causality_id": ns.causality_id}}))


def cmd_scan_endpoint(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/scan/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}]}}))


def cmd_action_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--action-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/actions/get_action_status/",
            {"request_data": {"group_action_id": int(ns.action_id)}}))


def cmd_uninstall_endpoint(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True, help="Agent ID to uninstall (from get-endpoints)")
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/delete/",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                            "value": [ns.endpoint_id]}]}}))


def cmd_abort_scan(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/abort_scan",
            {"request_data": {"filters": [{"field": "endpoint_id_list", "operator": "in",
                                           "value": [ns.endpoint_id]}]}}))


def cmd_quarantine_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--file-path", required=True)
    p.add_argument("--file-hash", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/quarantine/status",
            {"request_data": {"files": [{"endpoint_id": ns.endpoint_id,
                                         "file_path": ns.file_path,
                                         "file_hash": ns.file_hash}]}}))


def cmd_retrieve_files(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--files", nargs="+", required=True, help="File paths to retrieve")
    p.add_argument("--os", default="windows", choices=["windows", "linux", "macos"])
    ns = p.parse_args(args)
    out(api("/public_api/v1/endpoints/file_retrieval/",
            {"request_data": {
                "filters": [{"field": "endpoint_id_list", "operator": "in", "value": [ns.endpoint_id]}],
                "files": {ns.os: ns.files}
            }}))


def cmd_restore_file(args):
    p = argparse.ArgumentParser()
    p.add_argument("--file-hash", required=True)
    p.add_argument("--endpoint-id", default=None)
    ns = p.parse_args(args)
    body = {"request_data": {"file_hash": ns.file_hash}}
    if ns.endpoint_id:
        body["request_data"]["endpoint_id"] = ns.endpoint_id
    out(api("/public_api/v1/endpoints/restore/", body))


def cmd_file_retrieval_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--action-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/actions/file_retrieval_details",
            {"request_data": {"group_action_id": ns.action_id}}))


def cmd_terminate_process(args):
    p = argparse.ArgumentParser()
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--process-name", required=True)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    PROCESS_KILL_UID = "fd0a544a99a9421222b4f57a11839481"
    out(api("/public_api/v1/scripts/run_script/",
            {"request_data": {
                "script_uid": PROCESS_KILL_UID,
                "timeout": 600,
                "filters": [{"field": "endpoint_id_list", "operator": "in", "value": [ns.endpoint_id]}],
                "parameters_values": {"process_name": ns.process_name}
            }}))


def cmd_filter_endpoints(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hostname", default=None)
    p.add_argument("--ip", default=None)
    p.add_argument("--platform", default=None)
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    filters = []
    if ns.hostname:
        filters.append({"field": "hostname", "operator": "contains", "value": ns.hostname})
    if ns.ip:
        filters.append({"field": "ip_list", "operator": "in", "value": [ns.ip]})
    if ns.platform:
        filters.append({"field": "platform", "operator": "in", "value": [ns.platform]})
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if filters:
        body["request_data"]["filters"] = filters
    out(api("/public_api/v1/endpoints/get_endpoint/", body))


def cmd_endpoint_profiles(args):
    out(api("/public_api/v1/endpoints/get_profiles/",
            {"request_data": {"type": "prevention"}}))


def cmd_get_distributions(args):
    out(api("/public_api/v1/distributions/get_distributions",
            {"request_data": {}}))


def cmd_triage_presets(args):
    out(api("/public_api/v1/get_triage_presets",
            {"request_data": {}}))


def cmd_risky_users(args):
    out(api("/public_api/v1/get_risky_users", {}))


def cmd_risky_hosts(args):
    out(api("/public_api/v1/get_risky_hosts", {}))


# ─── Endpoints & Assets ───────────────────────────────────────────────────────

def cmd_get_endpoints(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hostname", default=None)
    p.add_argument("--ip", default=None)
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    filters = []
    if ns.hostname:
        filters.append({"field": "hostname", "operator": "contains", "value": ns.hostname})
    if ns.ip:
        filters.append({"field": "ip_list", "operator": "contains", "value": ns.ip})
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if filters:
        body["request_data"]["filters"] = filters
    out(api("/public_api/v1/endpoints/get_endpoints/", body))


def cmd_get_assets(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/assets/get_assets/",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


def cmd_get_vulns(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=25)
    ns = p.parse_args(args)
    # the older vulnerability endpoint times out; va-search endpoint works
    url = BASE + "/vulnerability-management/v1/vulnerability-finding/search"
    payload = json.dumps({"request_data": {"filter": {}, "page_size": ns.limit}}).encode()
    req = urllib.request.Request(url, data=payload, headers=_build_headers(), method="POST")
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            out(json.loads(resp.read()))
    except urllib.error.HTTPError as e:
        out({"http_error": e.code, "body": e.read().decode(errors="replace")[:2000]})
    except Exception as e:
        out({"error": str(e)})


def cmd_search_vulns(args):
    p = argparse.ArgumentParser()
    p.add_argument("--severity", default=None)
    p.add_argument("--kev", action="store_true")
    p.add_argument("--fix-available", action="store_true")
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    SEV_MAP = {"CRITICAL": "SEV_070_CRITICAL", "HIGH": "SEV_060_HIGH",
               "MEDIUM": "SEV_050_MEDIUM", "LOW": "SEV_040_LOW"}
    conditions = []
    if ns.severity:
        conditions.append({"FIELD": "SEVERITY", "OPERATOR": "EQ",
                           "VALUE": SEV_MAP.get(ns.severity.upper(), ns.severity)})
    if ns.kev:
        conditions.append({"FIELD": "IS_KEV", "OPERATOR": "EQ", "VALUE": True})
    if ns.fix_available:
        conditions.append({"FIELD": "FIX_AVAILABLE", "OPERATOR": "EQ", "VALUE": True})
    body = {"request_data": {
        "filter": {"AND": conditions} if conditions else {},
        "sort": [{"FIELD": "CORTEX_VULNERABILITY_RISK_SCORE", "ORDER": "DESC"}],
        "page_size": ns.limit,
    }}
    url = BASE + "/vulnerability-management/v1/vulnerability-finding/search"
    payload = json.dumps(body).encode()
    req = urllib.request.Request(url, data=payload, headers=_build_headers(), method="POST")
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            out(json.loads(resp.read()))
    except urllib.error.HTTPError as e:
        out({"http_error": e.code, "body": e.read().decode(errors="replace")[:2000]})
    except Exception as e:
        out({"error": str(e)})


def cmd_asset_by_id(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Asset ID")
    ns = p.parse_args(args)
    out(api(f"/public_api/v1/assets/{ns.id}/", {"request_data": {}}))


def cmd_assessment_results(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/compliance/get_assessment_results/",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


# ─── Detection / Correlation Rules ────────────────────────────────────────────

def cmd_list_rules(args):
    p = argparse.ArgumentParser()
    p.add_argument("--filter", default=None)
    ns = p.parse_args(args)
    body = {"request_data": {"search_from": 0, "search_to": 50}}
    if ns.filter:
        body["request_data"]["filters"] = [{"field": "name", "operator": "contains", "value": ns.filter}]
    out(api("/public_api/v1/correlations/get/", body))


def cmd_create_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--xql", required=True)
    p.add_argument("--severity", default="medium")
    p.add_argument("--category", default="Threat Intelligence")
    p.add_argument("--schedule", default="0 * * * *")
    p.add_argument("--description", default="Created via cortex-cli")
    ns = p.parse_args(args)
    SEV_MAP = {"low": "SEV_020_LOW", "medium": "SEV_030_MEDIUM", "high": "SEV_040_HIGH",
               "critical": "SEV_070_CRITICAL"}
    rule = {
        "name": ns.name,
        "description": ns.description,
        "xql_query": ns.xql,
        "severity": SEV_MAP.get(ns.severity.lower(), ns.severity),
        "alert_name": ns.name,
        "alert_description": ns.description,
        "alert_category": ns.category.upper().replace(" ", "_"),
        "alert_type": None,
        "alert_domain": "DOMAIN_SECURITY",
        "alert_fields": {},
        "is_enabled": False,
        "execution_mode": "SCHEDULED",
        "search_window": "10 minutes",
        "simple_schedule": "10 minutes",
        "crontab": ns.schedule,
        "timezone": "UTC",
        "dataset": "alerts",
        "action": "ALERTS",
        "mapping_strategy": "AUTO",
        "suppression_enabled": False,
        "suppression_duration": None,
        "suppression_fields": None,
        "user_defined_severity": None,
        "user_defined_category": None,
        "mitre_defs": {},
        "investigation_query_link": None,
        "drilldown_query_timeframe": "ALERT",
        "lookup_mapping": None,
    }
    out(api("/public_api/v1/correlations/insert/", {"request_data": [rule]}))


def cmd_delete_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    out(api("/public_api/v1/correlations/delete/",
            {"request_data": {"filters": [{"field": "rule_id", "operator": "EQ", "value": ns.id}]}}))


def cmd_get_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Rule ID (numeric)")
    ns = p.parse_args(args)
    out(api("/public_api/v1/correlations/get",
            {"request_data": {"filters": [{"field": "rule_id", "operator": "in", "value": [int(ns.id)]}]}}))


def cmd_insert_bioc(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--type", default="OTHER",
                   choices=["OTHER","EXECUTION","PERSISTENCE","EVASION","LATERAL_MOVEMENT",
                            "PRIVILEGE_ESCALATION","CREDENTIAL_ACCESS","COLLECTION",
                            "EXFILTRATION","RECONNAISSANCE","DISCOVERY","INFILTRATION"])
    p.add_argument("--severity", default="SEV_020_LOW")
    p.add_argument("--sha256", default=None, help="SHA256 hash to use as indicator value")
    ns = p.parse_args(args)
    # Build indicator — use sha256 value if provided to avoid "already exists" dedup
    indicator = {}
    if ns.sha256:
        indicator = {"type": "HASH", "value": ns.sha256}
    bioc = {
        "name": ns.name,
        "type": ns.type,
        "severity": ns.severity,
        "status": "disabled",
        "is_xql": False,
        "comment": "Created via cortex-cli",
        "indicator": indicator,
        "mitre_tactic_id_and_name": [],
        "mitre_technique_id_and_name": [],
    }
    out(api("/public_api/v1/bioc/insert", {"request_data": [bioc]}))


def cmd_get_biocs(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/bioc/get",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


# ─── IOC Management ───────────────────────────────────────────────────────────

def cmd_get_indicators(args):
    p = argparse.ArgumentParser()
    p.add_argument("--type", default=None)
    p.add_argument("--value", default=None)
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    filters = []
    if ns.type:
        filters.append({"field": "type", "operator": "eq", "value": ns.type})
    if ns.value:
        filters.append({"field": "indicator", "operator": "eq", "value": ns.value})
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if filters:
        body["request_data"]["filters"] = filters
    out(api("/public_api/v1/indicators/get", body))


def cmd_blocklist(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hashes", nargs="+", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/hash_exceptions/blocklist/",
            {"request_data": {"hash_list": ns.hashes, "comment": "blocked via cortex-cli"}}))


def cmd_allowlist(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hashes", nargs="+", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/hash_exceptions/allowlist/",
            {"request_data": {"hash_list": ns.hashes, "comment": "allowed via cortex-cli"}}))


def cmd_insert_indicators(args):
    p = argparse.ArgumentParser()
    p.add_argument("--indicator", required=True)
    p.add_argument("--type", required=True, help="ip, domain, hash, filename, url")
    p.add_argument("--reputation", default="BAD", choices=["GOOD", "SUSPICIOUS", "BAD"])
    p.add_argument("--comment", default="")
    ns = p.parse_args(args)
    out(api("/public_api/v1/indicators/insert_jsons",
            {"request_data": {"indicators": [
                {"indicator": ns.indicator, "type": ns.type,
                 "reputation": ns.reputation, "comment": ns.comment}
            ]}}))


def cmd_insert_indicators_csv(args):
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True, help="CSV content string OR path to file")
    ns = p.parse_args(args)
    csv_path = Path(ns.csv)
    if csv_path.exists():
        csv_data = csv_path.read_text()
    else:
        csv_data = ns.csv
    out(api("/public_api/v1/indicators/insert_csv",
            {"request_data": csv_data}))


def cmd_allowlist_files(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hashes", nargs="+", required=True)
    p.add_argument("--comment", default="allowed via cortex-cli")
    ns = p.parse_args(args)
    out(api("/public_api/v1/hash_exceptions/allowlist",
            {"request_data": {"hash_list": ns.hashes, "comment": ns.comment}}))


def cmd_blocklist_files(args):
    p = argparse.ArgumentParser()
    p.add_argument("--hashes", nargs="+", required=True)
    p.add_argument("--comment", default="blocked via cortex-cli")
    ns = p.parse_args(args)
    out(api("/public_api/v1/hash_exceptions/blocklist",
            {"request_data": {"hash_list": ns.hashes, "comment": ns.comment}}))


def cmd_ingest_indicators_csv(args):
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True, help="Path to CSV file")
    ns = p.parse_args(args)
    try:
        csv_data = Path(ns.file).read_text()
    except FileNotFoundError:
        out({"error": f"File not found: {ns.file}"})
        return
    out(api("/public_api/v1/indicators/insert_csv", {"request_data": csv_data}))


# ─── Playbooks ────────────────────────────────────────────────────────────────

def cmd_list_playbooks(args):
    p = argparse.ArgumentParser()
    p.add_argument("--query", default="", help="Name filter")
    p.add_argument("--limit", type=int, default=20)
    ns = p.parse_args(args)
    # /public_api/v1/playbook/ returns 500; XSOAR public path works
    out(api("/xsoar/public/v1/playbook/search",
            {"query": ns.query, "page": 0, "size": ns.limit,
             "sort": [{"field": "name", "asc": True}]}))


def cmd_run_playbook(args):
    p = argparse.ArgumentParser()
    p.add_argument("--playbook-id", required=True, help="Playbook UUID (from list-playbooks)")
    p.add_argument("--issue-id", required=True, help="Incident/case ID")
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    # XSOAR public endpoint for running a playbook on a case
    r = api("/xsoar/public/v1/playbook/run",
            {"incidentID": ns.issue_id, "playbookID": ns.playbook_id,
             "version": -1, "runAll": False})
    if "http_error" in r and r["http_error"] in (404, 405):
        # Fallback only when the tenant does not support the first endpoint.
        r = api("/public_api/v1/playbook/start_playbook/",
                {"request_data": {"incident_id": ns.issue_id, "playbook_id": ns.playbook_id}})
    out(r)


def cmd_get_playbook(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", default=None)
    p.add_argument("--id", default=None)
    ns = p.parse_args(args)
    if not ns.name and not ns.id:
        out({"error": "--name or --id required"}); return
    # Use XSOAR search API (public API /playbooks/get returns ZIP which is hard to handle)
    query = ns.name or ns.id or ""
    r = api("/xsoar/public/v1/playbook/search",
            {"query": query, "page": 0, "size": 5,
             "sort": [{"field": "name", "asc": True}]})
    if "http_error" not in r and "error" not in r:
        out(r); return
    # Fallback: public API ZIP endpoint
    filt = {"field": "name", "value": ns.name} if ns.name else {"field": "id", "value": ns.id}
    raw, ct = api_binary("/public_api/v1/playbooks/get",
                         data={"request_data": {"filter": filt}})
    if raw is None:
        out({"error": ct}); return
    if raw[:2] == b"PK":  # ZIP magic
        import zipfile, io
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                names = zf.namelist()
                yaml_files = [n for n in names if n.endswith((".yml", ".yaml"))]
                fname = yaml_files[0] if yaml_files else names[0]
                content = zf.read(fname).decode("utf-8")
                out({"zip_files": names, "yaml_file": fname, "yaml_content": content})
        except Exception as e:
            out({"error": f"ZIP parse error: {e}", "size_bytes": len(raw)})
    else:
        try:
            out(json.loads(raw))
        except Exception:
            out({"raw_bytes": len(raw), "content_type": ct})


def _read_playbook_zip(path):
    limit = 16 * 1024 * 1024
    if path.suffix.lower() != ".zip" or not path.is_file():
        raise ValueError("Expected a ZIP file")
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("ZIP exceeds size limit")
    # Rebuild the archive so only the checked files are sent to the tenant.
    result = io.BytesIO()
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive, zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as clean:
            entries = [entry for entry in archive.infolist() if not entry.is_dir()]
            if not entries or sum(entry.file_size for entry in entries) > limit:
                raise ValueError("ZIP is empty or exceeds size limit")
            names = set()
            for entry in entries:
                name = entry.filename
                parts = name.split("/")
                if (any(part in ("", ".", "..") for part in parts) or "\\" in name
                        or ":" in name or name in names or not name.lower().endswith((".yaml", ".yml"))):
                    raise ValueError("ZIP contains an unsupported file")
                payload = archive.read(entry)
                if not payload.strip():
                    raise ValueError("ZIP contains empty YAML")
                payload.decode("utf-8")
                names.add(name)
                clean.writestr(name, payload)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise ValueError("Could not read the playbook ZIP") from error
    return result.getvalue()


def cmd_upload_playbook(args):
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True, help="Path to ZIP file containing playbook YAML")
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    try:
        zip_data = _read_playbook_zip(Path(ns.file))
    except (OSError, ValueError):
        out({"error": "Choose a ZIP containing only playbook YAML files, up to 16 MiB"})
        return
    # Build multipart/form-data body manually (field: "file", filename: "playbook.zip")
    boundary = "----CortexCLIBoundary" + secrets.token_hex(8)
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="playbook.zip"\r\n'
        f"Content-Type: application/zip\r\n\r\n"
    ).encode() + zip_data + f"\r\n--{boundary}--\r\n".encode()
    hdrs = _build_headers()
    hdrs["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    # Remove JSON content-type override (set above)
    url = BASE + "/public_api/v1/playbooks/insert"
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    try:
        with _API_OPENER.open(req, timeout=60) as resp:
            raw = resp.read()
            try:
                out(json.loads(raw))
            except Exception:
                out({"success": True, "response": raw.decode(errors="replace")[:500]})
    except urllib.error.HTTPError as e:
        out({"http_error": e.code, "body": e.read().decode(errors="replace")[:1000]})
    except Exception as e:
        out({"error": str(e)})


def cmd_delete_playbook(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", default=None)
    p.add_argument("--id", default=None)
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    if not ns.name and not ns.id:
        out({"error": "--name or --id required"}); return
    filt = {"field": "name", "value": ns.name} if ns.name else {"field": "id", "value": ns.id}
    out(api("/public_api/v1/playbooks/delete",
            {"request_data": {"filter": filt}}))


# ─── Script Execution ─────────────────────────────────────────────────────────

def cmd_list_scripts(args):
    p = argparse.ArgumentParser()
    p.add_argument("--filter", default=None, help="Filter by name")
    ns = p.parse_args(args)
    body = {"request_data": {}}
    if ns.filter:
        body["request_data"]["filters"] = [{"field": "name", "operator": "contains", "value": ns.filter}]
    out(api("/public_api/v1/scripts/get_scripts", body))


def cmd_get_script(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    ns = p.parse_args(args)
    # get_scripts uses operator "in" with list value; get_script_metadata uses uid
    out(api("/public_api/v1/scripts/get_scripts",
            {"request_data": {"filters": [{"field": "name", "operator": "in", "value": [ns.name]}]}}))


def cmd_script_metadata(args):
    p = argparse.ArgumentParser()
    p.add_argument("--uid", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/scripts/get_script_metadata",
            {"request_data": {"script_uid": ns.uid}}))


def cmd_run_script(args):
    p = argparse.ArgumentParser()
    p.add_argument("--uid", required=True, help="Script UID (from list-scripts)")
    p.add_argument("--endpoint-id", required=True)
    p.add_argument("--params", default="{}", help="JSON parameters for the tenant-approved script")
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    params = json.loads(ns.params)
    out(api("/public_api/v1/scripts/run_script/",
            {"request_data": {
                "script_uid": ns.uid,
                "timeout": 600,
                "filters": [{"field": "endpoint_id_list", "operator": "in", "value": [ns.endpoint_id]}],
                "parameters_values": params
            }}))


def cmd_script_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--action-id", required=True, help="Numeric action ID returned by run-script")
    ns = p.parse_args(args)
    out(api("/public_api/v1/scripts/get_script_execution_status",
            {"request_data": {"action_id": int(ns.action_id)}}))


def cmd_script_results(args):
    p = argparse.ArgumentParser()
    p.add_argument("--action-id", required=True, help="Numeric action ID returned by run-script")
    ns = p.parse_args(args)
    out(api("/public_api/v1/scripts/get_script_execution_results",
            {"request_data": {"action_id": int(ns.action_id)}}))


# ─── War Room / Notes ─────────────────────────────────────────────────────────

def cmd_add_note(args):
    p = argparse.ArgumentParser()
    p.add_argument("--case-id", required=True, help="Case ID (e.g. 123) or alert ID")
    p.add_argument("--note", required=True)
    ns = p.parse_args(args)
    # /incidents/add_incident_note/ returns 500 on this tenant; use war-room entries API
    war_id = f"CASE-{ns.case_id}" if not ns.case_id.startswith("CASE-") else ns.case_id
    out(api("/public_api/v1/entries/insert", {"id": war_id, "data": ns.note}))


def cmd_get_notes(args):
    p = argparse.ArgumentParser()
    p.add_argument("--case-id", required=True, help="Case ID (e.g. 123) or alert ID")
    ns = p.parse_args(args)
    # /incidents/get_incident_notes/ returns 500; use war-room entries API
    war_id = f"CASE-{ns.case_id}" if not ns.case_id.startswith("CASE-") else ns.case_id
    out(api("/public_api/v1/entries/get", {"id": war_id, "filter": {"pagesize": 50}}))


def cmd_war_room_add(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Alert ID or CASE-{id}")
    p.add_argument("--data", required=True, help="Text or !command")
    ns = p.parse_args(args)
    out(api("/public_api/v1/entries/insert",
            {"id": ns.id, "data": ns.data}))


def cmd_war_room_get(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="Alert ID or CASE-{id}")
    p.add_argument("--pagesize", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/entries/get",
            {"id": ns.id, "filter": {"pagesize": ns.pagesize}}))


# ─── Integrations ─────────────────────────────────────────────────────────────

def cmd_list_integrations(args):
    p = argparse.ArgumentParser()
    p.add_argument("--filter", default=None)
    ns = p.parse_args(args)
    body = {"name": ns.filter} if ns.filter else {}
    # Try the XSOAR public API first
    r = api("/xsoar/public/v1/settings/integration/search", body)
    if "http_error" in r or "error" in r:
        # Fall back to public API
        r = api("/settings/integration-search", body)
    out(r)


def cmd_integration_commands(args):
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True, help="Integration name")
    ns = p.parse_args(args)
    body = {"name": ns.name}
    r = api("/xsoar/public/v1/settings/integration/search", body)
    if "http_error" in r or "error" in r:
        r = api("/settings/integration-search", body)
    out(r)


# ─── Widgets ──────────────────────────────────────────────────────────────────

def cmd_get_widgets(args):
    p = argparse.ArgumentParser()
    p.add_argument("--key", default=None, help="Widget key filter")
    ns = p.parse_args(args)
    body = {"request_data": {}}
    if ns.key:
        body["request_data"]["filters"] = [{"field": "widget_key", "operator": "in", "value": [ns.key]}]
    out(api("/public_api/v1/widgets/get", body))


def cmd_insert_widgets(args):
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True, help="JSON widget data")
    ns = p.parse_args(args)
    out(api("/public_api/v1/widgets/insert",
            {"request_data": json.loads(ns.data)}))


def cmd_delete_widgets(args):
    p = argparse.ArgumentParser()
    p.add_argument("--keys", nargs="+", required=True, help="Widget keys to delete")
    p.add_argument("--confirm", action="store_true", required=True, help="Confirm the tenant action")
    ns = p.parse_args(args)
    out(api("/public_api/v1/widgets/delete",
            {"request_data": {"widget_keys": ns.keys}}))


# ─── Audit ────────────────────────────────────────────────────────────────────

def cmd_audit_log(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    # /audit/management/logs/ returns 500; use /audits/management_logs (working path)
    out(api("/public_api/v1/audits/management_logs",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


def cmd_audit_logs(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--type", default=None, help="Filter by log type (e.g., AUTH)")
    ns = p.parse_args(args)
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if ns.type:
        body["request_data"]["filters"] = [{"field": "type", "operator": "in", "value": [ns.type]}]
    out(api("/public_api/v1/audits/management_logs", body))


def cmd_get_audit_log(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=10)
    ns = p.parse_args(args)
    out(api("/public_api/v1/audits/management_logs",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


def cmd_audit_agent_reports(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/audits/agents_reports",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


# ─── VA V2 ────────────────────────────────────────────────────────────────────

def cmd_vuln_finding(args):
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True, help="CVE ID or finding platform ID")
    ns = p.parse_args(args)
    url = BASE + f"/vulnerability-management/v1/vulnerability-finding/{ns.id}"
    req = urllib.request.Request(url, headers=_build_headers(), method="GET")
    # Remove Content-Type for GET
    req.remove_header("Content-type")
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            out(json.loads(resp.read()))
    except urllib.error.HTTPError as e:
        out({"http_error": e.code, "body": e.read().decode(errors="replace")[:2000]})
    except Exception as e:
        out({"error": str(e)})


def cmd_ingest_scan_results(args):
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True, help="JSON scan results")
    ns = p.parse_args(args)
    out(api("/public_api/vulnerability-management/v1/external-scans/assets",
            json.loads(ns.data)))


def cmd_scan_import_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--job-id", required=True)
    ns = p.parse_args(args)
    url = BASE + f"/public_api/vulnerability-management/v1/external-scans/assets/jobs/{ns.job_id}"
    hdrs = _build_headers(); hdrs.pop("Content-Type", None)
    req = urllib.request.Request(url, headers=hdrs, method="GET")
    try:
        with _API_OPENER.open(req, timeout=30) as resp:
            out(json.loads(resp.read()))
    except urllib.error.HTTPError as e:
        out({"http_error": e.code, "body": e.read().decode(errors="replace")[:2000]})
    except Exception as e:
        out({"error": str(e)})


def cmd_trigger_scan(args):
    p = argparse.ArgumentParser()
    p.add_argument("--asset-id", required=True)
    p.add_argument("--scanner-type", default="CORTEX_XDR_AGENT")
    ns = p.parse_args(args)
    out(api("/public_api/vulnerability-management/v1/scan",
            {"asset_id": ns.asset_id, "scanner_type": ns.scanner_type}))


# ─── MDR / MTH ────────────────────────────────────────────────────────────────

def cmd_mdr_reports(args):
    p = argparse.ArgumentParser()
    p.add_argument("--status", default=None, help="Filter by status (e.g., 'New')")
    p.add_argument("--incident-id", default=None)
    p.add_argument("--source-id", default=None)
    ns = p.parse_args(args)
    if ns.source_id:
        payload = {"xsoar_source_ids": [ns.source_id]}
        path = "/public_api/v1/mth/child/get_reports_by_source_id"
    elif ns.incident_id:
        payload = {"incident_ids": [ns.incident_id]}
        path = "/public_api/v1/mth/child/get_reports_by_incident_id"
    elif ns.status:
        payload = {"report_statuses": [ns.status]}
        path = "/public_api/v1/mth/child/get_reports_by_statuses"
    else:
        payload = {}
        path = "/public_api/v1/mth/child/get_all_reports"
    out(api(path, {"request_data": payload}))


def cmd_mdr_comments(args):
    p = argparse.ArgumentParser()
    p.add_argument("--source-id", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/mth/child/get_comments",
            {"request_data": {"xsoar_source_id": ns.source_id}}))


def cmd_mdr_add_comment(args):
    p = argparse.ArgumentParser()
    p.add_argument("--source-id", required=True)
    p.add_argument("--comment", required=True)
    p.add_argument("--created-by", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/mth/child/add_comment",
            {"request_data": {"xsoar_source_id": ns.source_id,
                              "comment_text": ns.comment,
                              "comment_created_by": ns.created_by}}))


def cmd_mdr_update_status(args):
    p = argparse.ArgumentParser()
    p.add_argument("--source-id", required=True)
    p.add_argument("--status", required=True,
                   help="New, In Progress, On Hold, Resolved True Positive, etc.")
    ns = p.parse_args(args)
    out(api("/public_api/v1/mth/child/report/update/status",
            {"request_data": {"xsoar_source_id": ns.source_id,
                              "report_status": ns.status}}))


def cmd_mdr_assign(args):
    p = argparse.ArgumentParser()
    p.add_argument("--source-id", required=True)
    p.add_argument("--user", default=None)
    p.add_argument("--clear", action="store_true", help="Clear assignment")
    ns = p.parse_args(args)
    payload = {"xsoar_source_id": ns.source_id}
    if ns.clear:
        payload["user"] = None
    elif ns.user:
        payload["user"] = ns.user
    out(api("/public_api/v1/mth/child/report/update/assign",
            {"request_data": payload}))


# ─── Content Generators ───────────────────────────────────────────────────────

def _ensure_pack(pack_name, content_type):
    """Create pack directory structure, return content_dir path."""
    import re as _re, yaml as _yaml
    if not _re.match(r'^[A-Za-z0-9_\-]+$', pack_name):
        out({"error": f"Invalid pack_name '{pack_name}': only letters, digits, _ and - allowed"}); sys.exit(1)
    content_home = Path(os.path.expanduser("~/content/Packs"))
    pack_dir = content_home / pack_name
    # Ensure resolved path stays inside content_home (no path traversal)
    if not str(pack_dir.resolve()).startswith(str(content_home.resolve())):
        out({"error": f"Path traversal detected in pack_name: {pack_name}"}); sys.exit(1)
    content_dir = pack_dir / content_type
    content_dir.mkdir(parents=True, exist_ok=True)
    # Create minimal pack metadata if absent
    metadata = pack_dir / "pack_metadata.json"
    if not metadata.exists():
        metadata.write_text(json.dumps({
            "name": pack_name, "description": pack_name,
            "support": "community", "currentVersion": "1.0.0",
            "author": "cortex-cli", "url": "", "email": "",
            "categories": [], "tags": [], "useCases": [], "keywords": [],
            "marketplaces": ["marketplacev2"]
        }, indent=2))
    return content_dir


def cmd_create_playbook(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--description", default="")
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "Playbooks")
    safe_name = ns.name.replace(" ", "_")
    playbook = {
        "id": safe_name, "name": ns.name, "version": -1,
        "description": ns.description, "starttaskid": "0",
        "tasks": {"0": {"id": "0", "taskid": "start", "type": "start",
                        "task": {"id": "start", "version": -1, "name": ""},
                        "nexttasks": {"#none#": ["1"]}, "separatecontext": False}},
        "view": '{"linkLabelsPosition": {}, "paper": {"dimensions": {"height": 490, "width": 830, "x": 50, "y": 50}}}',
        "inputs": [], "outputs": [], "fromversion": "8.7.0",
        "marketplaces": ["marketplacev2"]
    }
    fpath = content_dir / f"playbook-{safe_name}.yml"
    fpath.write_text(_yaml.dump(playbook, default_flow_style=False))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_dashboard(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--description", default="")
    ns = p.parse_args(args)
    content_dir = _ensure_pack(ns.pack_name, "Dashboards")
    safe_id = ns.name.replace(" ", "_").lower()
    dashboard = {
        "id": safe_id, "name": ns.name, "description": ns.description,
        "version": -1, "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "layout": {"tabs": [{"id": "tab1", "name": "Main", "sections": []}]}
    }
    fpath = content_dir / f"dashboard-{safe_id}.json"
    fpath.write_text(json.dumps(dashboard, indent=2))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_report(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--description", default="")
    ns = p.parse_args(args)
    content_dir = _ensure_pack(ns.pack_name, "Reports")
    safe_id = ns.name.replace(" ", "_").lower()
    report = {
        "id": safe_id, "name": ns.name, "description": ns.description,
        "version": -1, "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "orientation": "portrait", "sections": []
    }
    fpath = content_dir / f"report-{safe_id}.json"
    fpath.write_text(json.dumps(report, indent=2))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_layout(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    ns = p.parse_args(args)
    content_dir = _ensure_pack(ns.pack_name, "CaseLayouts")
    safe_id = ns.name.replace(" ", "_").lower()
    layout = {
        "id": safe_id, "name": ns.name, "group": "case", "version": -1,
        "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "tabs": [{"id": "tab1", "name": "Summary", "sections": []}]
    }
    fpath = content_dir / f"layoutscontainer-{safe_id}.json"
    fpath.write_text(json.dumps(layout, indent=2))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_layout_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--layout-id", required=True)
    ns = p.parse_args(args)
    content_dir = _ensure_pack(ns.pack_name, "CaseLayoutRules")
    safe_id = ns.name.replace(" ", "_").lower()
    rule = {
        "id": safe_id, "name": ns.name, "layout_id": ns.layout_id,
        "version": -1, "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "conditions": []
    }
    fpath = content_dir / f"caselayoutrule-{safe_id}.json"
    fpath.write_text(json.dumps(rule, indent=2))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_field(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--field-id", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--type", default="shortText",
                   choices=["shortText", "longText", "number", "date", "boolean",
                            "singleSelect", "multiSelect", "grid"])
    p.add_argument("--description", default="")
    p.add_argument("--values", default=None, help="JSON array for singleSelect/multiSelect")
    ns = p.parse_args(args)
    content_dir = _ensure_pack(ns.pack_name, "CaseFields")
    field = {
        "id": ns.field_id, "name": ns.name, "cliName": ns.field_id,
        "type": ns.type, "description": ns.description,
        "version": -1, "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "associatedToAll": True
    }
    if ns.values:
        field["selectValues"] = json.loads(ns.values)
    fpath = content_dir / f"casefield-{ns.field_id}.json"
    fpath.write_text(json.dumps(field, indent=2))
    out({"success": True, "file": str(fpath), "field_id": ns.field_id})


def cmd_create_parsing_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", required=True)
    p.add_argument("--vendor", default="")
    p.add_argument("--product", default="")
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "ParsingRules")
    safe_id = ns.name.replace(" ", "_").lower()
    rule = {
        "id": safe_id, "name": ns.name, "version": -1,
        "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "rules": [{"id": f"{safe_id}_rule", "dataset": [ns.dataset], "vendor": ns.vendor,
                   "product": ns.product, "rules": ''}]
    }
    fpath = content_dir / f"parsingrule-{safe_id}.yml"
    fpath.write_text(_yaml.dump(rule, default_flow_style=False))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_modeling_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", required=True)
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "ModelingRules")
    safe_id = ns.name.replace(" ", "_").lower()
    rule = {
        "id": safe_id, "name": ns.name, "version": -1,
        "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "rules": f"[MODEL: dataset=\"{ns.dataset}\"]",
        "schema": {"fields": {}}
    }
    fpath = content_dir / f"modelingrule-{safe_id}.yml"
    fpath.write_text(_yaml.dump(rule, default_flow_style=False))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_create_assets_rule(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "AssetsModelingRules")
    safe_id = ns.name.replace(" ", "_").lower()
    rule = {
        "id": safe_id, "name": ns.name, "version": -1,
        "fromVersion": "8.7.0", "marketplaces": ["marketplacev2"],
        "rules": "", "schema": {"fields": {}}
    }
    fpath = content_dir / f"assetsmodelrule-{safe_id}.yml"
    fpath.write_text(_yaml.dump(rule, default_flow_style=False))
    out({"success": True, "file": str(fpath), "name": ns.name})


def cmd_scaffold_collector(args):
    p = argparse.ArgumentParser()
    p.add_argument("--vendor", required=True)
    p.add_argument("--product", required=True)
    p.add_argument("--pack-name", default=None)
    ns = p.parse_args(args)
    vendor = ns.vendor.title()
    product = ns.product.title()
    pack_name = ns.pack_name or f"{vendor}{product}EventCollector"
    content_dir = _ensure_pack(pack_name, "Integrations")
    int_name = f"{vendor}{product}EventCollector"
    int_dir = content_dir / int_name
    int_dir.mkdir(exist_ok=True)
    # Write minimal integration YAML
    yaml_content = f"""name: {int_name}
display: {vendor} {product} Event Collector
category: Analytics & SIEM
description: Collects events from {vendor} {product}
commonfields:
  id: {int_name}
  version: -1
configuration:
  - display: API URL
    name: url
    type: 0
    required: true
  - display: API Key
    name: api_key
    type: 4
    required: true
script:
  script: '-'
  type: python
  subtype: python3
  isfetchevents: true
  runonce: false
fromversion: 8.7.0
marketplaces:
  - marketplacev2
"""
    (int_dir / f"{int_name}.yml").write_text(yaml_content)
    (int_dir / f"{int_name}.py").write_text(
        f'"""Event Collector for {vendor} {product}."""\nimport demistomock as demisto\n\ndef main():\n    pass\n\nif __name__ == "__main__":\n    main()\n'
    )
    out({"success": True, "pack_name": pack_name, "integration": int_name, "dir": str(int_dir)})


# ─── Content Generator: Agentix ───────────────────────────────────────────────

def cmd_create_agentix_action(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--display-name", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--underlying-type", required=True, choices=["command", "script", "playbook"])
    p.add_argument("--underlying-id", required=True)
    p.add_argument("--underlying-name", required=True)
    p.add_argument("--requires-approval", action="store_true")
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "AgentIXAction")
    safe_id = ns.name.replace(" ", "_").lower()
    action = {
        "commonfields": {"id": safe_id, "version": -1},
        "display": ns.display_name, "name": ns.name, "tags": [],
        "category": "Utilities", "description": ns.description,
        "args": [], "outputs": [],
        "underlyingcontentitem": {
            "id": ns.underlying_id, "name": ns.underlying_name,
            "type": ns.underlying_type, "version": -1
        },
        "requiresuserapproval": ns.requires_approval,
        "marketplaces": ["platform"], "supportedModules": ["agentix"]
    }
    fpath = content_dir / f"{safe_id}.yml"
    fpath.write_text(_yaml.dump(action, default_flow_style=False))
    out({"success": True, "file": str(fpath), "action_name": ns.name})


def cmd_create_agentix_agent(args):
    p = argparse.ArgumentParser()
    p.add_argument("--pack-name", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--color", default="#3498DB")
    p.add_argument("--visibility", default="private", choices=["public", "private"])
    ns = p.parse_args(args)
    import yaml as _yaml
    content_dir = _ensure_pack(ns.pack_name, "AgentIXAgent")
    safe_id = ns.name.replace(" ", "_").lower()
    agent = {
        "commonfields": {"id": safe_id, "version": -1},
        "name": ns.name, "description": ns.description,
        "color": ns.color, "visibility": ns.visibility,
        "marketplaces": ["platform"], "supportedModules": ["agentix"]
    }
    fpath = content_dir / f"{safe_id}.yml"
    fpath.write_text(_yaml.dump(agent, default_flow_style=False))
    out({"success": True, "file": str(fpath), "agent_name": ns.name})


# ─── Dev Guides ───────────────────────────────────────────────────────────────

def _guide_cmd(module, attr):
    def _cmd(args):
        text = _load_guide_constant(module, attr)
        out({"guide": text})
    return _cmd


cmd_xsoar_pattern_guide = _guide_cmd("xsoar_dev_guides", "PATTERN_RECOGNITION_GUIDE")
cmd_xsoar_best_practices = _guide_cmd("xsoar_dev_guides", "THREADING_BEST_PRACTICES")
cmd_playbook_ops_guide = _guide_cmd("xsoar_dev_guides", "PLAYBOOK_OPERATIONS_GUIDE")
cmd_event_collector_guide = _guide_cmd("xsoar_dev_guides", "EVENT_COLLECTOR_GUIDE")
cmd_feed_guide = _guide_cmd("xsoar_dev_guides", "FEED_GUIDE")
cmd_layout_guide = _guide_cmd("xsoar_dev_guides", "LAYOUT_GUIDE")
cmd_long_running_guide = _guide_cmd("xsoar_dev_guides", "LONG_RUNNING_GUIDE")
cmd_mirroring_guide = _guide_cmd("xsoar_dev_guides", "MIRRORING_GUIDE")
cmd_scheduled_cmds_guide = _guide_cmd("xsoar_dev_guides", "SCHEDULED_COMMANDS_GUIDE")
cmd_slack_guide = _guide_cmd("slack_interactive_workflows", "SLACK_INTERACTIVE_WORKFLOWS_GUIDE")
cmd_building_blocks = _guide_cmd("playbook_blocks", "PLAYBOOK_BUILDING_BLOCKS")
def cmd_content_guide(args):
    """Returns the XSIAM content types guide by importing and calling the MCP function."""
    try:
        import asyncio
        for p in [MCP_SRC, MCP_COMPONENTS]:
            if p not in sys.path:
                sys.path.insert(0, p)
        import importlib
        mod = importlib.import_module("xsiam_content_generator")
        # Extract guide text from source using a minimal async call
        src = open(mod.__file__).read()
        import re
        match = re.search(r'guide\s*=\s*"""(.*?)"""\s*\n\s*return create_response', src, re.DOTALL)
        if match:
            out({"guide": match.group(1)})
        else:
            out({"guide": "XSIAM Content Guide: see ./cortex_mcp_components/xsiam_content_generator.py get_xsiam_content_guide()"})
    except Exception as e:
        out({"guide": f"[Guide unavailable: {e}]"})


# ─── Xpanse / Exposure Management ────────────────────────────────────────────

def cmd_xpanse_assets(args):
    p = argparse.ArgumentParser()
    p.add_argument("--type", default=None)
    p.add_argument("--ip", default=None)
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    filters = []
    if ns.type:
        filters.append({"field": "type", "operator": "eq", "value": ns.type})
    if ns.ip:
        filters.append({"field": "ip_address", "operator": "contains", "value": ns.ip})
    body = {"request_data": {"search_from": 0, "search_to": ns.limit}}
    if filters:
        body["request_data"]["filters"] = filters
    out(api("/public_api/v1/assets/get_assets_internet_exposure/", body))


def cmd_xpanse_services(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=50)
    ns = p.parse_args(args)
    out(api("/public_api/v1/assets/get_external_services/",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


def cmd_xpanse_ranges(args):
    out(api("/public_api/v1/assets/get_external_ip_address_ranges/", {"request_data": {}}))


def cmd_xpanse_tag(args):
    p = argparse.ArgumentParser()
    p.add_argument("--asset-ids", nargs="+", required=True)
    p.add_argument("--tags", nargs="+", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/assets/tags/assets_internet_exposure/assign/",
            {"request_data": {"filters": [{"field": "asm_id_list", "operator": "in",
                                           "value": ns.asset_ids}], "tags": ns.tags}}))


def cmd_xpanse_untag(args):
    p = argparse.ArgumentParser()
    p.add_argument("--asset-ids", nargs="+", required=True)
    p.add_argument("--tags", nargs="+", required=True)
    ns = p.parse_args(args)
    out(api("/public_api/v1/assets/tags/assets_internet_exposure/remove/",
            {"request_data": {"filters": [{"field": "asm_id_list", "operator": "in",
                                           "value": ns.asset_ids}], "tags": ns.tags}}))


def cmd_xpanse_incidents(args):
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=25)
    ns = p.parse_args(args)
    out(api("/public_api/v1/incidents/get_incidents/",
            {"request_data": {"search_from": 0, "search_to": ns.limit}}))


# ─── System ───────────────────────────────────────────────────────────────────

def cmd_tenant_info(args):
    out(api("/public_api/v1/system/get_tenant_info/", {"request_data": {}}))


def cmd_get_users(args):
    out(api("/public_api/v1/rbac/get_users/", {"request_data": {}}))


# ─── Command Registry ─────────────────────────────────────────────────────────

COMMANDS = {
    # Cases & Issues
    "get-cases": cmd_get_cases,
    "get-issues": cmd_get_issues,
    "update-issue": cmd_update_issue,
    "get-alert-events": cmd_get_alert_events,
    "create-issue": cmd_create_issue,
    "get-case-detail": cmd_get_case_detail,
    "get-contributing": cmd_get_contributing,
    "update-case": cmd_update_case,
    "update-ai-summary": cmd_update_ai_summary,
    "update-timeline": cmd_update_timeline,
    "get-alert-multi": cmd_get_alert_multi,
    # XQL
    "run-xql": cmd_run_xql,
    "get-datasets": cmd_get_datasets,
    "discover-schema": cmd_discover_schema,
    # Enrichment
    "enrich-ip": cmd_enrich_ip,
    "enrich-domain": cmd_enrich_domain,
    "enrich-hash": cmd_enrich_hash,
    "enrich-url": cmd_enrich_url,
    # Response
    "isolate": cmd_isolate,
    "unisolate": cmd_unisolate,
    "quarantine": cmd_quarantine,
    "terminate": cmd_terminate,
    "scan-endpoint": cmd_scan_endpoint,
    "action-status": cmd_action_status,
    "uninstall-endpoint": cmd_uninstall_endpoint,
    "abort-scan": cmd_abort_scan,
    "quarantine-status": cmd_quarantine_status,
    "retrieve-files": cmd_retrieve_files,
    "restore-file": cmd_restore_file,
    "file-retrieval-status": cmd_file_retrieval_status,
    "terminate-process": cmd_terminate_process,
    "filter-endpoints": cmd_filter_endpoints,
    "endpoint-profiles": cmd_endpoint_profiles,
    "get-distributions": cmd_get_distributions,
    "triage-presets": cmd_triage_presets,
    "risky-users": cmd_risky_users,
    "risky-hosts": cmd_risky_hosts,
    # Endpoints & Assets
    "get-endpoints": cmd_get_endpoints,
    "get-assets": cmd_get_assets,
    "get-vulns": cmd_get_vulns,
    "search-vulns": cmd_search_vulns,
    "asset-by-id": cmd_asset_by_id,
    "assessment-results": cmd_assessment_results,
    # Detection Rules
    "list-rules": cmd_list_rules,
    "create-rule": cmd_create_rule,
    "delete-rule": cmd_delete_rule,
    "get-rule": cmd_get_rule,
    "insert-bioc": cmd_insert_bioc,
    "get-biocs": cmd_get_biocs,
    # Playbooks
    "list-playbooks": cmd_list_playbooks,
    "run-playbook": cmd_run_playbook,
    "get-playbook": cmd_get_playbook,
    "upload-playbook": cmd_upload_playbook,
    "delete-playbook": cmd_delete_playbook,
    # IOC
    "get-indicators": cmd_get_indicators,
    "blocklist": cmd_blocklist,
    "allowlist": cmd_allowlist,
    "insert-indicators": cmd_insert_indicators,
    "insert-indicators-csv": cmd_insert_indicators_csv,
    "allowlist-files": cmd_allowlist_files,
    "blocklist-files": cmd_blocklist_files,
    "ingest-indicators-csv": cmd_ingest_indicators_csv,
    # Scripts
    "list-scripts": cmd_list_scripts,
    "get-script": cmd_get_script,
    "script-metadata": cmd_script_metadata,
    "run-script": cmd_run_script,
    "script-status": cmd_script_status,
    "script-results": cmd_script_results,
    # War Room
    "add-note": cmd_add_note,
    "get-notes": cmd_get_notes,
    "war-room-add": cmd_war_room_add,
    "war-room-get": cmd_war_room_get,
    # Integrations
    "list-integrations": cmd_list_integrations,
    "integration-commands": cmd_integration_commands,
    # Widgets
    "get-widgets": cmd_get_widgets,
    "insert-widgets": cmd_insert_widgets,
    "delete-widgets": cmd_delete_widgets,
    # Audit
    "audit-log": cmd_audit_log,
    "audit-logs": cmd_audit_logs,
    "get-audit-log": cmd_get_audit_log,
    "audit-agent-reports": cmd_audit_agent_reports,
    # VA V2
    "vuln-finding": cmd_vuln_finding,
    "ingest-scan-results": cmd_ingest_scan_results,
    "scan-import-status": cmd_scan_import_status,
    "trigger-scan": cmd_trigger_scan,
    # MDR
    "mdr-reports": cmd_mdr_reports,
    "mdr-comments": cmd_mdr_comments,
    "mdr-add-comment": cmd_mdr_add_comment,
    "mdr-update-status": cmd_mdr_update_status,
    "mdr-assign": cmd_mdr_assign,
    # Content Generators
    "create-playbook": cmd_create_playbook,
    "create-dashboard": cmd_create_dashboard,
    "create-report": cmd_create_report,
    "create-layout": cmd_create_layout,
    "create-layout-rule": cmd_create_layout_rule,
    "create-field": cmd_create_field,
    "create-parsing-rule": cmd_create_parsing_rule,
    "create-modeling-rule": cmd_create_modeling_rule,
    "create-assets-rule": cmd_create_assets_rule,
    "scaffold-collector": cmd_scaffold_collector,
    # Agentix
    "create-agentix-action": cmd_create_agentix_action,
    "create-agentix-agent": cmd_create_agentix_agent,
    # Dev Guides
    "xsoar-pattern-guide": cmd_xsoar_pattern_guide,
    "xsoar-best-practices": cmd_xsoar_best_practices,
    "playbook-ops-guide": cmd_playbook_ops_guide,
    "event-collector-guide": cmd_event_collector_guide,
    "feed-guide": cmd_feed_guide,
    "layout-guide": cmd_layout_guide,
    "long-running-guide": cmd_long_running_guide,
    "mirroring-guide": cmd_mirroring_guide,
    "scheduled-cmds-guide": cmd_scheduled_cmds_guide,
    "slack-guide": cmd_slack_guide,
    "building-blocks": cmd_building_blocks,
    "content-guide": cmd_content_guide,
    # Xpanse
    "xpanse-assets": cmd_xpanse_assets,
    "xpanse-services": cmd_xpanse_services,
    "xpanse-ranges": cmd_xpanse_ranges,
    "xpanse-tag": cmd_xpanse_tag,
    "xpanse-untag": cmd_xpanse_untag,
    "xpanse-incidents": cmd_xpanse_incidents,
    # System
    "tenant-info": cmd_tenant_info,
    "get-users": cmd_get_users,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(f"Usage: {sys.argv[0]} <command> [args...]")
        print(f"\nCommands ({len(COMMANDS)} total):")
        for cmd in sorted(COMMANDS):
            print(f"  {cmd}")
        sys.exit(1)
    COMMANDS[sys.argv[1]](sys.argv[2:])
