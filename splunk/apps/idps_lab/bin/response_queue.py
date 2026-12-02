#!/usr/bin/env python3
"""CLI cho analyst duyet hang cho chan (chay tren VM5).

  export SPLUNK_USER=... SPLUNK_PASSWORD=...
  python3 response_queue.py list
  python3 response_queue.py approve <request_id> --by <ten>
  python3 response_queue.py reject  <request_id> --by <ten>

approve: goi Block Agent voi dung hanh dong/tham so da xep hang roi ghi trang thai vao KV store.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idps_agent_client as client  # noqa: E402

APP_LOCAL = os.path.join(os.environ.get("SPLUNK_HOME", "/opt/splunk"), "etc", "apps", "idps_lab", "local")


def find(server_uri, auth, request_id):
    rows = client.kv_request(server_uri, auth, "GET", query={"request_id": request_id}) or []
    return rows[0] if rows else None


def decide(server_uri, auth, request_id, approve, by, agent_url, token_file, ca_file, agent_send=client.send_action):
    rec = find(server_uri, auth, request_id)
    if not rec:
        raise SystemExit("khong tim thay request_id " + request_id)
    if rec["status"] != "pending":
        raise SystemExit("yeu cau da o trang thai " + rec["status"])
    if approve:
        res = agent_send(agent_url, client.read_token(token_file), rec["action"], rec["params"],
                         int(rec["timeout_s"]), requested_by=by, reason="approved %s %s" % (rec["uc"], request_id),
                         ca_file=ca_file)
        rec["status"] = "executed" if res.get("result") == "ok" else "failed"
        rec["result"] = "%s %s" % (res.get("result"), res.get("reason", ""))
    else:
        rec["status"] = "rejected"
    rec["decided_by"], rec["decided_at"] = by, int(time.time())
    client.kv_request(server_uri, auth, "POST", path="/" + rec["_key"], payload=rec)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=("list", "approve", "reject"))
    ap.add_argument("request_id", nargs="?")
    ap.add_argument("--by", default=os.environ.get("USER", "analyst"))
    ap.add_argument("--server-uri", default="https://127.0.0.1:8089")
    ap.add_argument("--agent-url", default="https://10.0.9.1:8443")
    ap.add_argument("--token-file", default=os.path.join(APP_LOCAL, "block_agent.token"))
    ap.add_argument("--ca-file", default=os.path.join(APP_LOCAL, "block_agent_ca.pem"))
    args = ap.parse_args()
    auth = client.auth_header()

    if args.command == "list":
        rows = client.kv_request(args.server_uri, auth, "GET", query={"status": "pending"}) or []
        for r in sorted(rows, key=lambda x: x.get("created", 0)):
            print("%s  %-6s %-13s %-40s sev=%s  %s" % (r["request_id"], r["uc"], r["action"],
                  r["params_key"], r["severity"], r["detection_name"]))
        print("%d dang cho duyet" % len(rows))
        return 0
    if not args.request_id:
        ap.error("can request_id")
    rec = decide(args.server_uri, auth, args.request_id, args.command == "approve", args.by,
                 args.agent_url, args.token_file, args.ca_file)
    print("%s -> %s %s" % (rec["request_id"], rec["status"], rec.get("result", "")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
