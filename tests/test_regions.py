import json
import re
import unittest
from model import regexes
from build_mihomo import build, render, ROOT, OUTPUT


class RegionTests(unittest.TestCase):
    def test_shared_cases(self):
        cases = json.loads((ROOT / "tests/region_cases.json").read_text(encoding="utf-8"))
        sr = regexes()
        groups = [g for g in build()["proxy-groups"] if g["name"].endswith("-AUTO")]
        for expected, labels in cases.items():
            for label in labels:
                with self.subTest(label=label):
                    want = [] if expected == "AMBIGUOUS" else [expected]
                    self.assertEqual([k for k, p in sr.items() if re.search(p, label)], want)
                    self.assertEqual([g["name"][:-5] for g in groups
                                      if re.search(g["filter"], label)
                                      and not re.search(g["exclude-filter"], label)], want)

    def test_generated_fragment(self):
        self.assertEqual(OUTPUT.read_bytes(), render().encode("utf-8"))
        groups = build("custom")["proxy-groups"]
        self.assertEqual(len(groups), 13)
        for g in groups:
            self.assertEqual(g["use"], ["custom"])
            self.assertEqual(g["empty-fallback"], "REJECT")
        for g in groups[-3:]:
            self.assertEqual(g["proxies"], ["REJECT"])
        with self.assertRaises(ValueError):
            build("invalid provider")
