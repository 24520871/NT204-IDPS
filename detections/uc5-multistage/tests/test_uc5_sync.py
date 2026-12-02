"""Kiem tra cac fixture chain_*.spl trong thu muc nay dung cung logic voi uc5_multistage_chain.spl.

Chay: python -m unittest discover -s detections/uc5-multistage/tests -v
(Khong chay SPL; chi chong de rule va fixture lech nhau. Ket qua ky vong xem dong dau moi fixture.)
"""
import glob
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RULE = os.path.join(HERE, "..", "uc5_multistage_chain.spl")
MARK = "\n| lookup uc5_stage_map"  # dau dong, khong khop dong chu thich


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def tail(path):
    text = read(path)
    return text[text.index(MARK) + 1:]


class SyncTests(unittest.TestCase):
    def test_fixtures_match_rule(self):
        fixtures = sorted(glob.glob(os.path.join(HERE, "chain_*.spl")))
        self.assertGreaterEqual(len(fixtures), 5)
        expected = tail(RULE)
        for f in fixtures:
            self.assertEqual(tail(f), expected, os.path.basename(f))

    def test_stage_map_covers_detections(self):
        mapped = {l.split(",")[0] for l in
                  read(os.path.join(ROOT, "splunk/apps/idps_lab/lookups/uc5_stage_map.csv")).splitlines()[1:]}
        names = set()
        for f in glob.glob(os.path.join(ROOT, "detections", "*", "*.spl")):
            for line in read(f).splitlines():
                if line.startswith("# name:"):
                    names.add(line.split(":", 1)[1].strip())
        for name in mapped:
            self.assertIn(name, names, "stage map tro toi rule khong ton tai: " + name)
        # Basic scan/brute force khong thuoc giai doan nao theo contract (exploit, egress, pivot, c2, exfil)
        unmapped = {n for n in names - mapped if not n.startswith("Basic -")}
        self.assertEqual(unmapped, {"UC5 - Multi-Stage Attack Chain"})


if __name__ == "__main__":
    unittest.main()
