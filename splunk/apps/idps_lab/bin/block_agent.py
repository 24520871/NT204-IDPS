#!/usr/bin/env python3
"""Splunk custom alert action `block_agent` (chay tren VM5).

Tham so (alert_actions.conf / savedsearches.conf):
  mode      auto | queue     auto: goi Block Agent ngay; queue: dua vao hang cho analyst duyet
  action    block_src | block_dst | block_egress | isolate_host
  timeout_s thoi gian hieu luc cua lenh chan (giay)

An toan: mode=auto CHI duoc phep voi action=block_src va uc=basic (Bang 3.3). Truong hop khac
tu dong chuyen sang queue de analyst duyet.
"""
import csv
import gzip
import json
import os
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idps_agent_client as client  # noqa: E402

APP_LOCAL = os.path.join(os.environ.get("SPLUNK_HOME", "/opt/splunk"), "etc", "apps", "idps_lab", "local")
DEFAULT_AGENT_URL = "https://10.0.9.1:8443"
MAX_ROWS = 50  # tran an toan: 1 lan chay khong chan qua nhieu doi tuong


def log(msg):
    print("block_agent: " + msg, file=sys.stderr)


def read_rows(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def effective_mode(mode, action, uc):
    return "auto" if (mode == "auto" and action == "block_src" and uc == "basic") else "queue"


def process(rows, cfg, session_key, server_uri, agent_send=client.send_action, kv=client):
    """Tra ve so dong da xu ly. Tach khoi main de test."""
    actions = [a.strip() for a in (cfg.get("action") or "").split(",") if a.strip()]  # UC5: nhieu hanh dong, giu thu tu
    timeout_s = int(cfg.get("timeout_s") or client.DEFAULT_TIMEOUT_S)
    agent_url = cfg.get("agent_url") or DEFAULT_AGENT_URL
    ca_file = cfg.get("ca_file") or os.path.join(APP_LOCAL, "block_agent_ca.pem")
    token_file = cfg.get("token_file") or os.path.join(APP_LOCAL, "block_agent.token")
    done, seen = 0, set()
    for row, action in ((r, a) for r in rows[:MAX_ROWS] for a in actions):
        params = client.build_params(action, row)
        if params is None:
            log("bo qua dong thieu truong cho %s: %s" % (action, row.get("src_ip")))
            continue
        key = client.params_key(params)
        if (action, key) in seen:
            continue
        seen.add((action, key))
        uc = row.get("uc", "")
        mode = effective_mode(cfg.get("mode", "queue"), action, uc)
        reason = "%s %s" % (row.get("detection_name", "")[:60].replace(",", " "), uc)
        if mode == "auto":
            res = agent_send(agent_url, client.read_token(token_file), action, params, timeout_s,
                             requested_by="splunk-%s" % (uc or "alert"), reason=reason.strip()[:100],
                             ca_file=ca_file)
            log("auto %s %s -> %s (%s)" % (action, key, res.get("result"), res.get("reason", "")))
        else:
            auth = kv.auth_header(session_key=session_key)
            if kv.kv_find_pending(server_uri, auth, action, params):
                log("da co yeu cau cho duyet: %s %s" % (action, key))
                continue
            record = {
                "request_id": uuid.uuid4().hex[:12], "created": int(time.time()), "status": "pending",
                "action": action, "params": params, "params_key": key, "timeout_s": timeout_s,
                "uc": uc, "detection_name": row.get("detection_name", ""), "severity": row.get("severity", ""),
                "src_ip": row.get("src_ip", ""), "dest_ip": row.get("dest_ip", ""),
                "evidence": row.get("evidence", "")[:500], "decided_by": "", "decided_at": 0,
            }
            kv.kv_request(server_uri, auth, "POST", payload=record)
            log("queued %s %s (%s)" % (action, key, record["request_id"]))
        done += 1
    return done


def main():
    if len(sys.argv) < 2 or sys.argv[1] != "--execute":
        print("FATAL Unsupported execution mode (expected --execute)", file=sys.stderr)
        return 2
    payload = json.loads(sys.stdin.read())
    rows = read_rows(payload["results_file"])
    process(rows, payload.get("configuration", {}), payload.get("session_key"), payload.get("server_uri", "https://127.0.0.1:8089"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
