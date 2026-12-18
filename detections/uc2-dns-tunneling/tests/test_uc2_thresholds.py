"""Mo phong phep tinh cua rule UC2 - DNS Tunneling Anomaly bang Python (khong chay SPL).

Dieu kien canh bao doc truc tiep tu file .spl, nguong p99 doc tu baseline_hosts.csv.
Chay: python detections/uc2-dns-tunneling/tests/test_uc2_thresholds.py
"""
import base64
import collections
import csv
import math
import os
import random
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
RULE = os.path.join(ROOT, "detections", "uc2-dns-tunneling", "dns-tunneling-anomaly.spl")
HOSTS = os.path.join(ROOT, "splunk", "apps", "idps_lab", "lookups", "baseline_hosts.csv")
BENIGN = os.path.join(ROOT, "traffic", "domains_benign.txt")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def condition():
    """Dong `| where` cuoi cung cua rule, doi sang bieu thuc Python."""
    where = re.findall(r"^\| where (.+)$", read(RULE), re.M)[-1]
    return compile(where.replace(" AND ", " and ").replace(" OR ", " or "), RULE, "eval")


def entropy(s):
    return -sum(c / len(s) * math.log2(c / len(s)) for c in collections.Counter(s).values())


def alerts(queries, host="10.0.2.21"):
    """queries = [(qtype, fqdn)]; tra ve tap root_domain bi canh bao."""
    with open(HOSTS, encoding="utf-8", newline="") as f:
        base = {r["src_ip"]: r for r in csv.DictReader(f)}[host]
    groups = collections.defaultdict(list)
    for qtype, fqdn in queries:
        m = re.match(r"^(.+)\.([^.]+\.[^.]+)$", fqdn)
        if m:
            groups[m.group(2)].append((qtype, m.group(1)))
    cond, hit = condition(), set()
    for root, rows in groups.items():
        lens = [len(s) for _, s in rows]
        ents = [entropy(s) for _, s in rows]
        fields = {
            "unique_subdomains": len({s for _, s in rows}),
            "max_sub_len": max(lens), "avg_sub_len": sum(lens) / len(lens),
            "max_entropy": max(ents), "avg_entropy": sum(ents) / len(ents),
            "txt_null_ratio": sum(q in ("TXT", "NULL", "CNAME", "PRIVATE") for q, _ in rows) / len(rows),
            "thresh_len": float(base["p99_dns_sub_len"]), "thresh_ent": float(base["p99_dns_entropy"]),
        }
        if eval(cond, {"__builtins__": {}}, fields):  # bieu thuc lay tu rule trong repo
            hit.add(root)
    return hit


def benign_queries():
    return [tuple(line.split()) for line in read(BENIGN).splitlines() if line.strip() and not line.startswith("#")]


def tunnel_queries(rng, count=25, qtype=None):
    """Giong attacks/uc2/run_uc2_dnstunnel.sh --mode sim."""
    def label():
        return base64.b32encode(bytes(rng.randrange(256) for _ in range(32))).decode().rstrip("=").lower()[:52]
    return [(qtype or ("A" if i % 5 == 0 else "TXT"), "%s.%s.tun.evil-lab.test" % (label(), label()[:24]))
            for i in range(1, count + 1)]


class Uc2ThresholdTests(unittest.TestCase):
    def test_benign_domains_do_not_alert(self):
        queries = benign_queries()
        # lab.test: >= 10 subdomain, co ten DKIM entropy > 4.2 -> truoc day bi bao nham
        self.assertGreaterEqual(len({q for _, q in queries if q.endswith(".lab.test")}), 10)
        for host in ("10.0.2.10", "10.0.2.21"):  # VM4 chuyen tiep truy van cua VM6
            self.assertEqual(alerts(queries * 5, host), set())

    def test_tunnel_alerts(self):
        rng = random.Random(204)
        for host in ("10.0.2.10", "10.0.2.21"):
            for _ in range(50):
                self.assertEqual(alerts(benign_queries() + tunnel_queries(rng), host), {"evil-lab.test"})

    def test_short_a_only_tunnel_alerts(self):
        # 10-14 subdomain, khong TXT: chi con dieu kien entropy trung binh bat duoc
        self.assertEqual(alerts(tunnel_queries(random.Random(204), count=12, qtype="A")), {"evil-lab.test"})


if __name__ == "__main__":
    unittest.main()
