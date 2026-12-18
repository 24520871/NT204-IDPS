"""Kiem tra tinh cac file .spl: lookup chi dung cot co that, macro phai duoc dinh nghia.

Chay: python -m unittest discover -s detections/tests -v   (khong chay SPL)
"""
import csv
import glob
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
APP = os.path.join(ROOT, "splunk", "apps", "idps_lab")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def spl_files():
    return sorted(glob.glob(os.path.join(ROOT, "detections", "*", "*.spl"))
                  + glob.glob(os.path.join(ROOT, "evaluation", "**", "*.spl"), recursive=True))


def lookup_fields(text):
    """(ten lookup, [cot ben phia bang tra]) cho moi lenh `| lookup`."""
    for m in re.finditer(r"^\|\s*lookup\s+(\S+)\s+(.+)$", text, re.M):
        fields = []
        for part in re.split(r"\bOUTPUT(?:NEW)?\b", m.group(2)):
            part = re.sub(r"(\S+)\s+as\s+\S+", r"\1", part, flags=re.I)
            fields += [x for x in re.split(r"[,\s]+", part) if x]
        yield m.group(1), fields


class ReferenceTests(unittest.TestCase):
    def test_lookup_columns_exist(self):
        checked = 0
        for path in spl_files():
            for name, fields in lookup_fields(read(path)):
                table = os.path.join(APP, "lookups", name if name.endswith(".csv") else name + ".csv")
                with open(table, encoding="utf-8", newline="") as f:
                    header = next(csv.reader(f))
                for field in fields:
                    self.assertIn(field, header, "%s: lookup %s" % (os.path.relpath(path, ROOT), name))
                checked += 1
        self.assertGreater(checked, 0)

    def test_macros_defined(self):
        conf = read(os.path.join(APP, "default", "macros.conf"))
        defined = set(re.findall(r"^\[(\w+)\]", conf, re.M))
        body = "\n".join(l for l in conf.splitlines() if not l.startswith("#"))
        for label, text in [("macros.conf", body)] + [(p, read(p)) for p in spl_files()]:
            for macro in re.findall(r"`(\w+)`", text):
                self.assertIn(macro, defined, label)

    def test_mvexpand_not_on_internal_field(self):
        # Splunk: mvexpand khong ap dung cho truong noi bo (ten bat dau bang "_")
        paths = spl_files() + glob.glob(os.path.join(ROOT, "traffic", "*.spl"))
        for path in paths:
            self.assertNotRegex(read(path), r"\bmvexpand\s+_", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    unittest.main()
