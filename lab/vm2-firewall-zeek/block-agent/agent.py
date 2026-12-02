"""Block Agent (VM2).

Chi nghe tren mgmt-net, chi nhan yeu cau tu IP cua VM5 kem token (Bearer).
Chi chap nhan tap hanh dong co dinh; khong bao gio chay lenh tuy y:
  - tham so duoc validate la dia chi IPv4 don le (khong CIDR, khong chuoi tu do)
  - nft duoc goi bang danh sach tham so (khong qua shell)
  - IP trong allowlist (VM2, VM5, gateway, mgmt-net, admin) khong bao gio bi chan
Moi yeu cau (ke ca bi tu choi) deu ghi 1 dong JSON vao audit log -> UF -> index fw_audit.

Chi dung thu vien chuan cua Python 3.
"""
import hmac
import ipaddress
import json
import logging
import os
import re
import ssl
import subprocess
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# action -> (nft set, cac tham so bat buoc)
ACTIONS = {
    "block_src": ("blocked_src", ("src_ip",)),
    "block_dst": ("blocked_dst", ("dst_ip",)),
    "block_egress": ("blocked_egress", ("src_ip", "dst_ip")),
    "isolate_host": ("isolated_hosts", ("host_ip",)),
}
ALLOWED_ACTIONS = tuple(ACTIONS)

DEFAULT_TIMEOUT_S = 1800  # 30 phut (Bang 3.3: Basic)
MIN_TIMEOUT_S = 60
MAX_TIMEOUT_S = 86400
MAX_BODY_BYTES = 4096
NFT_TABLE = ("inet", "idps")
_SAFE_TEXT = re.compile(r"^[A-Za-z0-9_.@:\- ]{1,200}$")

log = logging.getLogger("block-agent")


class RequestError(Exception):
    def __init__(self, status: int, reason: str):
        super().__init__(reason)
        self.status = status
        self.reason = reason


def validate_ip(value) -> str:
    """Chi nhan chuoi IPv4 don le, khong loopback/multicast/reserved/unspecified."""
    if not isinstance(value, str):
        raise ValueError("ip must be a string")
    ip = ipaddress.IPv4Address(value)  # ValueError neu sai dinh dang (ke ca co khoang trang/CIDR)
    if str(ip) != value:
        raise ValueError("ip not in canonical form")
    if ip.is_unspecified or ip.is_loopback or ip.is_multicast or ip.is_reserved or ip.is_link_local:
        raise ValueError("ip not blockable")
    return str(ip)


def parse_allowlist(text: str):
    nets = []
    for item in (text or "").split(","):
        item = item.strip()
        if item:
            nets.append(ipaddress.ip_network(item, strict=False))
    return nets


def run_nft(args):
    """Goi nft bang danh sach tham so (khong shell). Tach rieng de test mock duoc."""
    subprocess.run(["nft", *args], check=True, capture_output=True, text=True, timeout=10)


class Config:
    def __init__(self, bind="127.0.0.1", port=8443, client_ip="", token="", allowlist=None,
                 audit_log="/var/log/block-agent/audit.jsonl", cert=None, key=None,
                 max_timeout_s=MAX_TIMEOUT_S):
        self.bind = bind
        self.port = port
        self.client_ip = client_ip
        self.token = token
        self.allowlist = allowlist or []
        self.audit_log = audit_log
        self.cert = cert
        self.key = key
        self.max_timeout_s = max_timeout_s

    @classmethod
    def from_env(cls, env=os.environ):
        token_file = env.get("BLOCK_AGENT_TOKEN_FILE", "/etc/block-agent/token")
        with open(token_file, encoding="ascii") as f:
            token = f.read().strip()
        if len(token) < 16:
            raise SystemExit("token qua ngan (>= 16 ky tu)")
        client_ip = validate_ip(env.get("BLOCK_AGENT_CLIENT_IP", ""))
        return cls(
            bind=validate_ip(env.get("BLOCK_AGENT_BIND", "")),
            port=int(env.get("BLOCK_AGENT_PORT", "8443")),
            client_ip=client_ip,
            token=token,
            allowlist=parse_allowlist(env.get("BLOCK_AGENT_ALLOWLIST", "")),
            audit_log=env.get("BLOCK_AGENT_AUDIT_LOG", "/var/log/block-agent/audit.jsonl"),
            cert=env.get("BLOCK_AGENT_CERT") or None,
            key=env.get("BLOCK_AGENT_KEY") or None,
            max_timeout_s=int(env.get("BLOCK_AGENT_MAX_TIMEOUT_S", str(MAX_TIMEOUT_S))),
        )


class Agent:
    def __init__(self, config: Config, nft=run_nft):
        self.config = config
        self.nft = nft
        self._lock = threading.Lock()

    # ---- audit ----
    def audit(self, action, params, requested_by, result, timeout_s, reason):
        record = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "action": action,
            "params": params,
            "requested_by": requested_by,
            "result": result,
            "timeout_s": timeout_s,
            "reason": reason,
        }
        line = json.dumps(record, ensure_ascii=True)
        try:
            with self._lock:
                os.makedirs(os.path.dirname(os.path.abspath(self.config.audit_log)), exist_ok=True)
                with open(self.config.audit_log, "a", encoding="ascii") as f:
                    f.write(line + "\n")
        except OSError as exc:
            log.error("khong ghi duoc audit: %s", exc)
        return record

    # ---- logic ----
    def _is_allowlisted(self, ip: str) -> bool:
        addr = ipaddress.IPv4Address(ip)
        return any(addr in net for net in self.config.allowlist)

    def _validate(self, body):
        if not isinstance(body, dict):
            raise RequestError(400, "body must be a JSON object")
        action = body.get("action")
        if action not in ACTIONS:
            raise RequestError(400, "unknown action")
        nft_set, required = ACTIONS[action]

        params = body.get("params")
        if not isinstance(params, dict) or set(params) != set(required):
            raise RequestError(400, "params must be exactly: " + ",".join(required))
        clean = {}
        for k in required:
            try:
                clean[k] = validate_ip(params[k])
            except ValueError as exc:
                raise RequestError(400, "invalid %s: %s" % (k, exc))

        timeout_s = body.get("timeout_s", DEFAULT_TIMEOUT_S)
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, int):
            raise RequestError(400, "timeout_s must be an integer")
        if not MIN_TIMEOUT_S <= timeout_s <= self.config.max_timeout_s:
            raise RequestError(400, "timeout_s out of range %d..%d" % (MIN_TIMEOUT_S, self.config.max_timeout_s))

        requested_by = body.get("requested_by", "unknown")
        reason = body.get("reason", "")
        for name, val in (("requested_by", requested_by), ("reason", reason)):
            if not isinstance(val, str) or (val and not _SAFE_TEXT.match(val)):
                raise RequestError(400, "invalid " + name)

        for k, ip in clean.items():
            if self._is_allowlisted(ip):
                raise RequestError(403, "allowlisted: %s" % ip)
        return action, nft_set, clean, timeout_s, requested_by, reason

    @staticmethod
    def _element(params, timeout_s):
        ips = [params[k] for k in ("src_ip", "dst_ip", "host_ip") if k in params]
        return "{ %s timeout %ds }" % (" . ".join(ips), timeout_s)

    def handle(self, body, client_label="unknown"):
        """Tra ve (http_status, dict). Moi nhanh deu ghi audit."""
        raw_action = body.get("action") if isinstance(body, dict) else None
        raw_params = body.get("params") if isinstance(body, dict) else None
        try:
            action, nft_set, params, timeout_s, requested_by, reason = self._validate(body)
        except RequestError as exc:
            self.audit(raw_action if isinstance(raw_action, str) else "invalid",
                       raw_params if isinstance(raw_params, dict) else {}, client_label, "rejected", 0, exc.reason)
            return exc.status, {"result": "rejected", "reason": exc.reason}

        try:
            self.nft(["add", "element", *NFT_TABLE, nft_set, self._element(params, timeout_s)])
        except (subprocess.SubprocessError, OSError) as exc:
            detail = getattr(exc, "stderr", None) or str(exc)
            log.error("nft loi: %s", detail)
            self.audit(action, params, requested_by, "error", timeout_s, "nft failed")
            return 500, {"result": "error", "reason": "nft failed"}

        self.audit(action, params, requested_by, "ok", timeout_s, reason)
        return 200, {"result": "ok", "action": action, "params": params, "timeout_s": timeout_s}


def make_handler(agent: Agent):
    cfg = agent.config

    class Handler(BaseHTTPRequestHandler):
        server_version = "BlockAgent"
        sys_version = ""

        def log_message(self, fmt, *args):  # khong in IP/duong dan ra stderr mac dinh
            log.info("%s %s", self.client_address[0], fmt % args)

        def _send(self, status, payload):
            data = json.dumps(payload).encode("ascii")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            client = self.client_address[0]
            if client != cfg.client_ip:
                agent.audit("invalid", {}, client, "rejected", 0, "client ip not allowed")
                return self._send(403, {"result": "rejected", "reason": "forbidden"})
            supplied = self.headers.get("Authorization", "")
            if not hmac.compare_digest(supplied.encode("utf-8", "replace"), ("Bearer " + cfg.token).encode()):
                agent.audit("invalid", {}, client, "rejected", 0, "bad token")
                return self._send(401, {"result": "rejected", "reason": "unauthorized"})
            if self.path != "/v1/action":
                return self._send(404, {"result": "rejected", "reason": "not found"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if not 0 < length <= MAX_BODY_BYTES:
                agent.audit("invalid", {}, client, "rejected", 0, "bad body size")
                return self._send(400, {"result": "rejected", "reason": "bad body size"})
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                agent.audit("invalid", {}, client, "rejected", 0, "bad json")
                return self._send(400, {"result": "rejected", "reason": "bad json"})
            status, payload = agent.handle(body, client_label=client)
            self._send(status, payload)

        def do_GET(self):
            self._send(405, {"result": "rejected", "reason": "method not allowed"})

    return Handler


def create_server(agent: Agent, bind=None, port=None, use_tls=True):
    cfg = agent.config
    server = ThreadingHTTPServer((bind or cfg.bind, cfg.port if port is None else port), make_handler(agent))
    if use_tls:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cfg.cert, cfg.key)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
    return server


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    cfg = Config.from_env()
    use_tls = bool(cfg.cert and cfg.key)
    if not use_tls and os.environ.get("BLOCK_AGENT_ALLOW_PLAINTEXT") != "1":
        sys.exit("thieu BLOCK_AGENT_CERT/KEY (chi cho phep HTTP khi BLOCK_AGENT_ALLOW_PLAINTEXT=1, chi de test)")
    server = create_server(Agent(cfg), use_tls=use_tls)
    log.info("listening %s:%d tls=%s", cfg.bind, cfg.port, use_tls)
    server.serve_forever()


if __name__ == "__main__":
    main()
