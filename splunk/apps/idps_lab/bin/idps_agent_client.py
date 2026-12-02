"""Thu vien dung chung (VM5): goi Block Agent va thao tac KV store `pending_actions`.

Chi dung thu vien chuan. Duoc dung boi block_agent.py (alert action) va response_queue.py (CLI duyet).
"""
import base64
import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

# Hanh dong -> {tham so cua Block Agent: cac cot ung vien trong ket qua detection (cot dau tien khong rong thang)}
# attacker_ip / victim_ip / c2_ip chi co o ket qua UC5; cac rule khac roi ve src_ip / dest_ip.
ACTION_PARAMS = {
    "block_src": {"src_ip": ("attacker_ip", "src_ip")},
    "block_dst": {"dst_ip": ("c2_ip", "dest_ip")},
    "block_egress": {"src_ip": ("src_ip",), "dst_ip": ("dest_ip",)},
    "isolate_host": {"host_ip": ("victim_ip", "src_ip")},
}
DEFAULT_TIMEOUT_S = 1800
KV_PATH = "/servicesNS/nobody/idps_lab/storage/collections/data/pending_actions"


def build_params(action, row):
    """Tao params cho Block Agent tu 1 dong ket qua; None neu thieu truong."""
    mapping = ACTION_PARAMS.get(action)
    if not mapping:
        return None
    params = {}
    for param, columns in mapping.items():
        val = next((v for v in ((row.get(c) or "").strip() for c in columns) if v), "")
        if not val:
            return None
        params[param] = val
    return params


def read_token(path):
    with open(path, encoding="ascii") as f:
        return f.read().strip()


def _agent_context(base_url, ca_file):
    if not base_url.startswith("https://"):
        return None
    ctx = ssl.create_default_context(cafile=ca_file) if ca_file else ssl.create_default_context()
    ctx.check_hostname = True  # cert cua agent co SAN = IP mgmt cua VM2
    return ctx


def send_action(base_url, token, action, params, timeout_s=DEFAULT_TIMEOUT_S,
                requested_by="splunk", reason="", ca_file=None):
    """Goi Block Agent; tra ve dict co them khoa http_status."""
    body = json.dumps({"action": action, "params": params, "timeout_s": timeout_s,
                       "requested_by": requested_by, "reason": reason}).encode("ascii")
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/action", data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=10, context=_agent_context(base_url, ca_file)) as resp:
            payload, status = json.loads(resp.read().decode("utf-8")), resp.status
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8"))
        except ValueError:
            payload = {"result": "error", "reason": "bad response"}
        status = exc.code
    except (urllib.error.URLError, OSError) as exc:
        payload, status = {"result": "error", "reason": "unreachable: %s" % exc}, 0
    payload["http_status"] = status
    return payload


# ---- KV store (splunkd) ----
def _splunkd_context(server_uri):
    host = urllib.parse.urlparse(server_uri).hostname
    if host in ("127.0.0.1", "localhost", "::1"):
        # splunkd tren loopback dung cert tu ky; chi bo qua xac thuc cho loopback
        return ssl._create_unverified_context()
    return ssl.create_default_context()


def auth_header(session_key=None, user=None, password=None):
    if session_key:
        return "Splunk " + session_key
    user = user or os.environ.get("SPLUNK_USER")
    password = password or os.environ.get("SPLUNK_PASSWORD")
    if not (user and password):
        raise SystemExit("thieu SPLUNK_USER/SPLUNK_PASSWORD")
    return "Basic " + base64.b64encode(("%s:%s" % (user, password)).encode()).decode()


def kv_request(server_uri, auth, method, path="", payload=None, query=None):
    url = server_uri.rstrip("/") + KV_PATH + path
    if query:
        url += "?" + urllib.parse.urlencode({"query": json.dumps(query)})
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": auth, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10, context=_splunkd_context(server_uri)) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw) if raw else None


def kv_find_pending(server_uri, auth, action, params):
    query = {"status": "pending", "action": action, "params_key": params_key(params)}
    return kv_request(server_uri, auth, "GET", query=query) or []


def params_key(params):
    return ",".join("%s=%s" % (k, params[k]) for k in sorted(params))
