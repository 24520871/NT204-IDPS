"""Unit + integration test cho Block Agent va alert action.

Chay: python -m unittest discover -s lab/vm2-firewall-zeek/block-agent/tests -v
Khong can nft/Splunk: nft duoc mock, KV store duoc gia lap.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "splunk", "apps", "idps_lab", "bin"))

import agent  # noqa: E402
import block_agent as action_script  # noqa: E402
import idps_agent_client as client  # noqa: E402

TOKEN = "t" * 32
CLIENT_IP = "127.0.0.1"  # IP "VM5" trong test (loopback chi dung o tang socket, khong qua validate_ip)


def make_agent(tmp, nft=None, **kw):
    calls = []

    def fake_nft(args):
        calls.append(args)
        if nft:
            nft(args)

    cfg = agent.Config(
        bind="127.0.0.1", port=0, client_ip=kw.get("client_ip", CLIENT_IP), token=TOKEN,
        allowlist=agent.parse_allowlist("10.0.0.1,10.0.9.10,10.0.9.0/24,10.0.1.1,10.0.2.1"),
        audit_log=os.path.join(tmp, "audit.jsonl"))
    return agent.Agent(cfg, nft=fake_nft), calls


def audit_lines(a):
    with open(a.config.audit_log, encoding="ascii") as f:
        return [json.loads(x) for x in f if x.strip()]


class HandleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a, self.calls = make_agent(self.tmp.name)

    def req(self, action="block_src", params=None, **kw):
        body = {"action": action, "params": params if params is not None else {"src_ip": "10.0.0.50"}}
        body.update(kw)
        return self.a.handle(body, client_label="10.0.9.10")

    def test_block_src_ok_builds_nft_args_without_shell(self):
        status, res = self.req(timeout_s=1800, requested_by="splunk-basic", reason="Basic - Port Scan")
        self.assertEqual((status, res["result"]), (200, "ok"))
        self.assertEqual(self.calls, [["add", "element", "inet", "idps", "blocked_src", "{ 10.0.0.50 timeout 1800s }"]])

    def test_each_action_uses_its_set(self):
        cases = [("block_dst", {"dst_ip": "10.0.0.12"}, "blocked_dst", "{ 10.0.0.12 timeout 1800s }"),
                 ("block_egress", {"src_ip": "10.0.2.21", "dst_ip": "10.0.0.13"}, "blocked_egress",
                  "{ 10.0.2.21 . 10.0.0.13 timeout 1800s }"),
                 ("isolate_host", {"host_ip": "10.0.1.10"}, "isolated_hosts", "{ 10.0.1.10 timeout 1800s }")]
        for action, params, nft_set, element in cases:
            self.calls.clear()
            status, _ = self.req(action, params)
            self.assertEqual(status, 200, action)
            self.assertEqual(self.calls, [["add", "element", "inet", "idps", nft_set, element]])

    def test_rejects_unknown_action_and_never_calls_nft(self):
        for action in ("run_cmd", "flush_ruleset", "", None, 5):
            status, res = self.a.handle({"action": action, "params": {"src_ip": "10.0.0.50"}})
            self.assertEqual((status, res["result"]), (400, "rejected"), action)
        self.assertEqual(self.calls, [])

    def test_rejects_bad_params(self):
        bad = ["10.0.0.0/24", "10.0.0.50; reboot", "10.0.0.50 ", "010.0.0.50", "::1", "0.0.0.0", "127.0.0.1",
               "224.0.0.1", "255.255.255.255", "1.2.3", 12345, None, "a b", "10.0.0.50 . 1.1.1.1"]
        for value in bad:
            status, _ = self.req("block_src", {"src_ip": value})
            self.assertEqual(status, 400, repr(value))
        self.assertEqual(self.calls, [])

    def test_rejects_wrong_or_extra_param_names(self):
        for params in ({}, {"dst_ip": "10.0.0.50"}, {"src_ip": "10.0.0.50", "dst_ip": "10.0.0.51"}, [], "x"):
            status, _ = self.req("block_src", params)
            self.assertEqual(status, 400, repr(params))
        status, _ = self.req("block_egress", {"src_ip": "10.0.2.21"})
        self.assertEqual(status, 400)

    def test_timeout_bounds(self):
        for t in (0, 59, 86401, -1, "30", 1.5, True):
            status, _ = self.req(timeout_s=t)
            self.assertEqual(status, 400, repr(t))
        for t in (60, 86400):
            self.assertEqual(self.req(timeout_s=t)[0], 200)

    def test_allowlist_never_blocked(self):
        for action, params in [("block_src", {"src_ip": "10.0.9.10"}),           # VM5
                               ("block_dst", {"dst_ip": "10.0.0.1"}),            # VM2 ext
                               ("isolate_host", {"host_ip": "10.0.9.77"}),       # mgmt-net CIDR
                               ("block_src", {"src_ip": "10.0.1.1"}),            # gateway
                               ("block_egress", {"src_ip": "10.0.2.21", "dst_ip": "10.0.2.1"})]:
            status, res = self.req(action, params)
            self.assertEqual(status, 403, (action, params))
            self.assertIn("allowlisted", res["reason"])
        self.assertEqual(self.calls, [])

    def test_text_fields_validated(self):
        self.assertEqual(self.req(requested_by="a;b")[0], 400)
        self.assertEqual(self.req(reason="x" * 201)[0], 400)
        self.assertEqual(self.req(requested_by=5)[0], 400)

    def test_nft_failure_returns_error_and_audits(self):
        a, _ = make_agent(self.tmp.name, nft=lambda args: (_ for _ in ()).throw(subprocess.CalledProcessError(1, "nft")))
        status, res = a.handle({"action": "block_src", "params": {"src_ip": "10.0.0.50"}})
        self.assertEqual((status, res["result"]), (500, "error"))
        self.assertEqual(audit_lines(a)[-1]["result"], "error")

    def test_every_request_audited_with_contract_fields(self):
        self.req(timeout_s=120, requested_by="splunk-basic", reason="r")
        self.req("block_src", {"src_ip": "10.0.9.10"})
        self.req("nope")
        lines = audit_lines(self.a)
        self.assertEqual([x["result"] for x in lines], ["ok", "rejected", "rejected"])
        self.assertEqual(set(lines[0]), {"ts", "action", "params", "requested_by", "result", "timeout_s", "reason"})
        self.assertEqual(lines[0]["params"], {"src_ip": "10.0.0.50"})
        self.assertEqual(lines[0]["timeout_s"], 120)
        self.assertRegex(lines[0]["ts"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a, self.calls = make_agent(self.tmp.name)
        self.server = agent.create_server(self.a, bind="127.0.0.1", port=0, use_tls=False)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]

    def post(self, body, token=TOKEN, path="/v1/action", raw=None):
        data = raw if raw is not None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(self.url + path, data=data, method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    GOOD = {"action": "block_src", "params": {"src_ip": "10.0.0.50"}}

    def test_good_request(self):
        self.assertEqual(self.post(self.GOOD)[0], 200)
        self.assertEqual(len(self.calls), 1)

    def test_bad_or_missing_token(self):
        for tok in ("wrong", None, ""):
            self.assertEqual(self.post(self.GOOD, token=tok)[0], 401, tok)
        self.assertEqual(self.calls, [])
        self.assertEqual(audit_lines(self.a)[-1]["reason"], "bad token")

    def test_wrong_client_ip_rejected_before_token_check(self):
        a, calls = make_agent(self.tmp.name, client_ip="10.0.9.10")  # khac IP ket noi that (127.0.0.1)
        server = agent.create_server(a, bind="127.0.0.1", port=0, use_tls=False)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = "http://127.0.0.1:%d" % server.server_address[1]
        self.assertEqual(self.post(self.GOOD)[0], 403)
        self.assertEqual(calls, [])

    def test_bad_json_path_and_size(self):
        self.assertEqual(self.post(None, raw=b"{not json")[0], 400)
        self.assertEqual(self.post(self.GOOD, path="/other")[0], 404)
        self.assertEqual(self.post(None, raw=b"x" * 5000)[0], 400)
        self.assertEqual(self.calls, [])

    def test_client_library_end_to_end(self):
        res = client.send_action(self.url, TOKEN, "block_dst", {"dst_ip": "10.0.0.12"}, 600, "splunk-uc4", "t")
        self.assertEqual((res["http_status"], res["result"]), (200, "ok"))
        res = client.send_action(self.url, "bad", "block_dst", {"dst_ip": "10.0.0.12"})
        self.assertEqual(res["http_status"], 401)
        res = client.send_action("http://127.0.0.1:1", TOKEN, "block_dst", {"dst_ip": "10.0.0.12"})
        self.assertEqual((res["http_status"], res["result"]), (0, "error"))


class FakeKV:
    """Gia lap client.kv_* de test alert action ma khong can splunkd."""

    def __init__(self):
        self.records = []
        self.auth_header = client.auth_header
        self.build_params = client.build_params
        self.params_key = client.params_key
        self.read_token = client.read_token
        self.DEFAULT_TIMEOUT_S = client.DEFAULT_TIMEOUT_S

    def kv_find_pending(self, uri, auth, action, params):
        return [r for r in self.records if r["status"] == "pending" and r["action"] == action
                and r["params"] == params]

    def kv_request(self, uri, auth, method, path="", payload=None, query=None):
        self.records.append(payload)


class ActionScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.token_file = os.path.join(self.tmp.name, "tok")
        with open(self.token_file, "w") as f:
            f.write(TOKEN)
        self.sent = []

        def fake_send(url, token, action, params, timeout_s, requested_by="", reason="", ca_file=None):
            self.sent.append((action, params, timeout_s, token))
            return {"result": "ok", "http_status": 200}

        self.send = fake_send
        self.kv = FakeKV()

    def run_rows(self, rows, **cfg):
        cfg.setdefault("token_file", self.token_file)
        return action_script.process(rows, cfg, "sessionkey", "https://127.0.0.1:8089",
                                     agent_send=self.send, kv=self.kv)

    def test_auto_basic_block_src_calls_agent(self):
        n = self.run_rows([{"src_ip": "1.2.3.4", "dest_ip": "10.0.1.10", "uc": "basic", "detection_name": "Basic - Port Scan"}],
                          mode="auto", action="block_src", timeout_s="1800")
        self.assertEqual(n, 1)
        self.assertEqual(self.sent, [("block_src", {"src_ip": "1.2.3.4"}, 1800, TOKEN)])
        self.assertEqual(self.kv.records, [])

    def test_auto_is_forced_to_queue_for_non_basic_or_other_actions(self):
        self.run_rows([{"src_ip": "10.0.1.10", "uc": "uc1"}], mode="auto", action="block_src")
        self.run_rows([{"src_ip": "1.2.3.4", "uc": "basic"}], mode="auto", action="isolate_host")
        self.assertEqual(self.sent, [])
        self.assertEqual([r["action"] for r in self.kv.records], ["block_src", "isolate_host"])
        self.assertTrue(all(r["status"] == "pending" for r in self.kv.records))

    def test_queue_mapping_and_dedup(self):
        rows = [{"src_ip": "10.0.2.21", "dest_ip": "10.0.0.13", "uc": "uc3", "detection_name": "UC3", "severity": "high", "evidence": "e"}] * 3
        self.run_rows(rows, mode="queue", action="block_egress", timeout_s="3600")
        self.run_rows(rows, mode="queue", action="block_egress", timeout_s="3600")  # lan chay sau: da co pending
        self.assertEqual(len(self.kv.records), 1)
        rec = self.kv.records[0]
        self.assertEqual(rec["params"], {"src_ip": "10.0.2.21", "dst_ip": "10.0.0.13"})
        self.assertEqual((rec["uc"], rec["timeout_s"], rec["decided_by"]), ("uc3", 3600, ""))

    def test_rows_missing_fields_are_skipped(self):
        n = self.run_rows([{"src_ip": "", "uc": "uc4"}, {"uc": "uc4"}], mode="queue", action="block_dst")
        self.assertEqual((n, self.kv.records), (0, []))

    def test_row_cap(self):
        rows = [{"src_ip": "1.1.%d.%d" % (i // 250, i % 250 + 1), "uc": "basic"} for i in range(200)]
        n = self.run_rows(rows, mode="auto", action="block_src")
        self.assertEqual(n, action_script.MAX_ROWS)

    UC5_ROW = {"src_ip": "10.0.0.10", "dest_ip": "10.0.1.10", "attacker_ip": "10.0.0.10", "victim_ip": "10.0.1.10",
               "c2_ip": "10.0.0.12", "uc": "uc5", "detection_name": "UC5 - Multi-Stage Attack Chain",
               "severity": "critical", "evidence": "uc5_chain"}

    def test_uc5_row_queues_three_actions_in_playbook_order(self):
        n = self.run_rows([self.UC5_ROW], mode="queue", action="block_dst,isolate_host,block_src", timeout_s="3600")
        self.assertEqual(n, 3)
        self.assertEqual([(r["action"], r["params"]) for r in self.kv.records],
                         [("block_dst", {"dst_ip": "10.0.0.12"}),
                          ("isolate_host", {"host_ip": "10.0.1.10"}),
                          ("block_src", {"src_ip": "10.0.0.10"})])
        self.assertEqual({r["uc"] for r in self.kv.records}, {"uc5"})
        self.assertEqual(self.sent, [])

    def test_uc5_never_auto_even_if_configured(self):
        self.run_rows([self.UC5_ROW], mode="auto", action="block_src,block_dst")
        self.assertEqual(self.sent, [])
        self.assertEqual(len(self.kv.records), 2)

    def test_uc5_without_c2_skips_only_that_action(self):
        row = dict(self.UC5_ROW, c2_ip="", dest_ip="")  # khong biet C2: khong duoc doan
        n = self.run_rows([row], mode="queue", action="block_dst,isolate_host,block_src")
        self.assertEqual(n, 2)
        self.assertEqual([r["action"] for r in self.kv.records], ["isolate_host", "block_src"])

    def test_build_params_uc5_columns_fall_back_to_src_dest(self):
        self.assertEqual(client.build_params("block_src", {"attacker_ip": "1.1.1.1", "src_ip": "2.2.2.2"}), {"src_ip": "1.1.1.1"})
        self.assertEqual(client.build_params("block_src", {"src_ip": "2.2.2.2"}), {"src_ip": "2.2.2.2"})
        self.assertEqual(client.build_params("block_dst", {"dest_ip": "3.3.3.3"}), {"dst_ip": "3.3.3.3"})

    def test_build_params(self):
        self.assertEqual(client.build_params("isolate_host", {"src_ip": "10.0.1.10"}), {"host_ip": "10.0.1.10"})
        self.assertIsNone(client.build_params("block_dst", {"src_ip": "1.1.1.1"}))
        self.assertIsNone(client.build_params("rm_rf", {"src_ip": "1.1.1.1"}))


if __name__ == "__main__":
    unittest.main()
