import ipaddress
from pathlib import Path
import re
import unittest
import warnings
from argparse import Namespace
from unittest.mock import patch

from model import (MANIFEST, ROOT, OUTPUT, compile_config, covers, group_graph, groups,
                   match, read_json, regexes, rule, run_cases, validate_rules)
from predicates import split_top
from update import cases_and_guards, parse, update


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            self.content, self.rules = compile_config()

    def test_split_and_nested_expression(self):
        line = "AND,((PROTOCOL,UDP),(AND,((DST-PORT,19302-19309),(GEOIP,CN)))),DIRECT"
        self.assertEqual(len(split_top(line)), 3)
        rs = [rule(line), rule("FINAL,PROXY")]
        self.assertEqual(match(rs, protocol="UDP", dst_port=19302, country="CN"), "DIRECT")
        self.assertEqual(match(rs, protocol="TCP", dst_port=19302, country="CN"), "PROXY")
        self.assertEqual(match(rs, protocol="UDP", dst_port=19302, country="US"), "PROXY")
        self.assertEqual(match(rs, protocol="UDP", dst_port=19302), "PROXY")

    def test_port_boundaries_and_protocols(self):
        rs = [rule("AND,((PROTOCOL,UDP),(DST-PORT,19302-19309)),REJECT"), rule("FINAL,PROXY")]
        for port in [19301, 19302, 19309, 19310, 1, 65535]:
            with self.subTest(port=port):
                self.assertEqual(match(rs, protocol="UDP", dst_port=port),
                                 "REJECT" if 19302 <= port <= 19309 else "PROXY")
                self.assertEqual(match(rs, protocol="TCP", dst_port=port), "PROXY")
        for port in [1, 65535]:
            self.assertEqual(match([rule(f"DST-PORT,{port},DIRECT")], dst_port=port), "DIRECT")
        for query in [{"protocol":"QUIC"}, {"dst_port":0}, {"dst_port":True}, {"dst_port":"3478"}]:
            with self.assertRaises(ValueError): match(rs, **query)

    def test_reject_malformed_grammar(self):
        bad = [
            "AND,((PROTOCOL,UDP),(DST-PORT,3478),DIRECT",
            "AND,((PROTOCOL,UDP)),DIRECT", "AND,(),DIRECT",
            "OR,((PROTOCOL,UDP),(DST-PORT,3478)),DIRECT",
            "NOT,((PROTOCOL,UDP)),DIRECT", "PROTOCOL,UDP,DIRECT",
            "AND,((PROTOCOL,QUIC),(DST-PORT,3478)),DIRECT",
            "AND,((PROTOCOL,udp),(DST-PORT,3478)),DIRECT",
            "AND,((PROTOCOL,UDP),(PROTOCOL,TCP)),DIRECT",
            "AND,((DST-PORT,1),(DST-PORT,2)),DIRECT",
            "AND,((FINAL,DIRECT),(DST-PORT,3478)),DIRECT",
            "AND,((PROTOCOL,UDP,DIRECT),(DST-PORT,3478)),DIRECT",
            "AND,((PROTOCOL,UDP),,(DST-PORT,3478)),DIRECT",
            "AND,((PROTOCOL,UDP),(UNKNOWN,1)),DIRECT",
            "AND,((PROTOCOL,UDP),(DST-PORT,3478)),DIRECT,no-resolve",
            "DOMAIN,x.test,DIRECT\n[Host]", "DOMAIN,x.test,[Rule]",
            "DOMAIN-KEYWORD,x;bad,DIRECT", "DOMAIN,x.test,DIRECT,",
            "AND,((PROTOCOL,UDP)(DST-PORT,3478)),DIRECT",
        ]
        bad += [f"DST-PORT,{port},DIRECT" for port in ["0", "65536", "2-1", "1-65536", "-1", "1:2", "1-2-3", "one"]]
        expr = "DST-PORT,3478"
        for _ in range(10): expr = "AND,((PROTOCOL,UDP),(" + expr + "))"
        bad.append(expr + ",DIRECT")
        for line in bad:
            with self.subTest(line=line), self.assertRaises(ValueError): rule(line)

    def test_privacy_and_domestic_boundary(self):
        for port in [3478, 5349, 19302, 19309]:
            self.assertEqual(match(self.rules, ip="1.1.1.1", country="AU", protocol="UDP", dst_port=port), "WebRTC-Privacy")
            self.assertEqual(match(self.rules, ip="223.5.5.5", country="CN", protocol="UDP", dst_port=port), "DIRECT")
            self.assertEqual(match(self.rules, protocol="UDP", dst_port=port), "WebRTC-Privacy")
        self.assertEqual(match(self.rules, protocol="TCP", dst_port=5349), "🚀 节点选择")
        self.assertEqual(match(self.rules, protocol="UDP", dst_port=50000), "🚀 节点选择")
        self.assertEqual(match(self.rules, domain="example.invalid", protocol="TCP", dst_port=443), "🚀 节点选择")

    def test_business_endpoints_precede_privacy(self):
        for domain, expected in {
            "stun.whatsapp.net":"Social-HK", "voice.discord.media":"Social-HK",
            "telegram.org":"Social-HK", "www.instagram.com":"Social-HK",
            "threads.net":"Social-HK", "www.facebook.com":"Social-HK",
            "api.openai.com":"AI-US", "api.deepseek.com":"DIRECT", "www.doubao.com":"DIRECT",
            "lx0.meituan.com":"DIRECT", "api.bilibili.com":"DIRECT",
            "api.spotify.com":"Spotify-V1", "api.binance.com":"Finance-Global",
            "www.hsbc.com.hk":"Finance-HK", "guzzoni.apple.com":"Apple-Special",
        }.items():
            with self.subTest(domain=domain):
                self.assertEqual(match(self.rules, domain=domain, protocol="UDP", dst_port=3478), expected)
        for ip in ["149.154.160.4", "2001:b28:f23d::1"]:
            self.assertEqual(match(self.rules, ip=ip, protocol="UDP", dst_port=3478), "Social-HK")

    def test_cidr_families_and_nested_cidr(self):
        for kind, net, inside, outside in [
            ("IP-CIDR", "192.0.2.0/24", "192.0.2.2", "192.0.3.2"),
            ("IP-CIDR6", "2001:db8::/32", "2001:db8::1", "2001:db9::1"),
        ]:
            rs = [rule(f"AND,((PROTOCOL,UDP),({kind},{net})),DIRECT"), rule("FINAL,PROXY")]
            self.assertEqual(match(rs, ip=inside, protocol="UDP"), "DIRECT")
            self.assertEqual(match(rs, ip=outside, protocol="UDP"), "PROXY")

    def test_provable_coverage_and_unknown_overlap(self):
        wide = rule("AND,((PROTOCOL,UDP),(DST-PORT,19302-19309)),DIRECT")
        narrow = rule("AND,((DST-PORT,19304),(PROTOCOL,UDP),(GEOIP,CN)),PROXY")
        self.assertTrue(covers(wide, narrow))
        self.assertFalse(covers(narrow, wide))
        m = read_json(MANIFEST)
        with self.assertRaisesRegex(ValueError, "shadowed"):
            validate_rules([("a", ["AND,((PROTOCOL,UDP),(DST-PORT,19302-19309)),DIRECT",
                                   "AND,((DST-PORT,19304),(PROTOCOL,UDP),(GEOIP,CN)),PROXY",
                                   "FINAL,PROXY"])], {"DIRECT", "PROXY"}, m)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            validate_rules([("a", ["DOMAIN,x.test,DIRECT", "AND,((PROTOCOL,UDP),(DST-PORT,3478)),PROXY", "FINAL,PROXY"])], {"DIRECT", "PROXY"}, m)
        self.assertTrue(any("partial/unproven" in str(w.message) for w in caught))

    def test_policy_validation(self):
        with self.assertRaisesRegex(ValueError, "unknown policy"):
            validate_rules([("p", ["AND,((PROTOCOL,UDP),(DST-PORT,3478)),Missing", "FINAL,DIRECT"])], {"DIRECT"}, read_json(MANIFEST))
        with self.assertRaisesRegex(ValueError, "cycle"):
            group_graph(["A = select,B", "B = select,A"])
        g = group_graph(groups())
        self.assertEqual(g["US-Stable"], ["REJECT"])
        self.assertEqual(g["WebRTC-Privacy"], ["REJECT", "🚀 节点选择", "DIRECT"])
        self.assertIn("🇰🇷 韩国节点", g["🚀 节点选择"])

    def test_ambiguous_region_labels(self):
        rx = regexes()
        for label in ["US-JP Relay", "香港 美国 01", "🇭🇰 SG 01"]:
            self.assertFalse(any(re.search(v, label) for v in rx.values()), label)
        self.assertRegex("US 01", rx["US"])
        self.assertNotRegex("USUAL", rx["US"])
        self.assertNotRegex("BUSAN", rx["US"])

    def test_determinism_and_existing_cases(self):
        self.assertEqual(self.content.encode(), OUTPUT.read_bytes())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            self.assertEqual(compile_config()[0], self.content)
        self.assertGreaterEqual(run_cases(self.rules), 44)

    def test_remote_conflicts_remain_enforced(self):
        m = read_json(MANIFEST)
        lock = read_json(ROOT / "upstream/sources.lock.json")
        empty = parse(b".unused.test\n", "domain-set", 1)
        feeds = {row["url"]: empty for key, row in lock["sources"].items() if key != "Telegram-IP"}
        feeds[lock["sources"]["China"]["url"]] = parse(b".office.com\n.microsoftonline.com\n.00cdn.com\n", "domain-set", 1)
        with patch("update.remotes", return_value=feeds):
            cases_and_guards(lock, m["sources"])
        feeds[lock["sources"]["China"]["url"]] = parse(b".office.com\n.microsoftonline.com\n.00cdn.com\n.reddit.com\n", "domain-set", 1)
        with patch("update.remotes", return_value=feeds), self.assertRaisesRegex(ValueError, "remote rules changed"):
            cases_and_guards(lock, m["sources"])

    def test_udp_fail_closed_and_dns_candidate(self):
        self.assertIn("udp-policy-not-supported-behaviour = REJECT", self.content)
        self.assertIn("hijack-dns = :53", self.content)
        self.assertIn("ipv6 = false", self.content)
        self.assertNotIn("stun-response-ip", self.content)

    def test_targeted_update_does_not_refresh_other_sources(self):
        row = read_json(ROOT / "upstream/sources.lock.json")["sources"]["Telegram-IP"]
        parsed = parse(("\n".join(row["cidrs"]) + "\n").encode(), "cidr", 5)
        args = Namespace(only=["Telegram-IP"], bootstrap=False, manual=[], summary=None, write=False)
        with patch("update.fetch_candidates", return_value={"Telegram-IP":(row,parsed)}) as fetched, \
             patch("update.cases_and_guards", return_value=71), patch("update.write_atomic") as write, \
             patch("builtins.print"):
            update(args)
        self.assertEqual(fetched.call_args.args[0], ["Telegram-IP"])
        write.assert_not_called()
        for ip in ["91.105.192.1", "91.108.20.1", "185.76.151.1", "2001:b28:f23c::1", "2a0a:f280::1"]:
            self.assertEqual(match(self.rules, ip=ip, protocol="UDP", dst_port=3478), "Social-HK")
