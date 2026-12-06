import ipaddress
import re
import unittest
from model import (MANIFEST, compile_config, group_graph, groups, match, read_json,
                   regexes, rule, stable_url, telegram_networks, validate_rules)
from update import parse

class RoutingTests(unittest.TestCase):
    def test_public_config(self):
        content, rs = compile_config()
        self.assertEqual(re.findall(r"^\[([^]]+)\]$", content, re.M), ["General","Proxy","Proxy Group","Rule","Host"])
        self.assertIn("\n[Proxy]\n\n[Proxy Group]\n",content)
        self.assertNotIn("update-url =",content)
        self.assertNotIn("_dns-sd",content.split("[Host]",1)[1])
        self.assertEqual(rs[-1].kind,"FINAL")
        self.assertNotRegex(content,r"raw\.githubusercontent\.com/[^/]+/[^/]+/(master|main)/")
        idx={r.value:i for i,r in enumerate(rs)}
        self.assertLess(idx["api.neixin.cn"],idx["cn"])
        self.assertLess(idx["gemini.google.com"],idx["google.com"])
        self.assertLess(idx["guzzoni.apple.com"],idx["apple.com"])

    def test_groups_and_other(self):
        items=group_graph(groups())
        self.assertEqual(items["Finance-HK"],["DIRECT","HK-Stable"])
        self.assertEqual(items["Finance-Global"],["SG-Stable","DIRECT"])
        self.assertEqual(items["Spotify-V1"],["DIRECT","🇭🇰 香港节点"])
        self.assertEqual(items["HK-Stable"],["REJECT"])
        self.assertEqual(items["SG-Stable"],["REJECT"])
        self.assertIn("🇺🇸 美国节点",items["Apple-Special"])
        # v1.2 explicitly adds the optional stable US group; automatic stays first.
        self.assertEqual(items["AI-US"],["🇺🇸 美国节点","US-Stable"])
        rx=regexes()
        for key,label in {"HK":"香港 02","TW":"台灣 01","JP":"JP02","US":"USA 03","SG":"SG 01","KR":"韩国 Seoul","DE":"DE Frankfurt 01","UK":"UK London 01","NL":"NL Amsterdam 01"}.items():
            self.assertRegex(label,rx[key])
            self.assertNotRegex(label,rx["OTHER"])
        for label,key in (("DE Frankfurt 01","DE"),("UK London 01","UK"),("NL Amsterdam 01","NL")):
            self.assertNotRegex(label,rx["OTHER"])
            self.assertRegex(label,rx[key])
        self.assertNotRegex("DEVELOPER",rx["DE"])
        self.assertNotRegex("UKRAINE",rx["UK"])
        self.assertNotRegex("FINLAND",rx["NL"])
        self.assertNotRegex("BUSAN",rx["US"])

    def test_stable_update_url(self):
        u="https://raw.githubusercontent.com/example/Shadowrocket-Personal-Rules/release/Shadowrocket.conf"
        self.assertIn("update-url = "+u,compile_config(update_url=u)[0])
        for bad in (u.replace("/release/","/main/"),u+"?token=x","https://example.org/conf"):
            with self.assertRaises(ValueError): stable_url(bad)

    def test_unsafe_duplicates_shadows_cycles_detected(self):
        manifest=read_json(MANIFEST)
        a={"DIRECT","PROXY","AI-US"}
        scenarios=(
            (("r",["DOMAIN,x.test,DIRECT","DOMAIN,x.test,PROXY"]), "duplicate"),
            (("r",["DOMAIN-SUFFIX,google.com,PROXY","DOMAIN,gemini.google.com,AI-US"]), "shadowed"),
            (("AI-US",["DOMAIN-SUFFIX,googleapis.com,AI-US"]), "shared suffix"),
            (("r",["IP-CIDR,10.0.0.0/8,DIRECT,no-resolve","IP-CIDR,10.8.0.0/16,DIRECT,no-resolve"]), "overlap"),
            (("r",["DOMAIN,api.test,UNKNOWN"]), "unknown policy"),
        )
        for pair,error in scenarios:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError,error):
                validate_rules([pair,("Final",["FINAL,PROXY"])],a,manifest)
        with self.assertRaisesRegex(ValueError,"cycle"):
            group_graph(["A = select,B","B = select,A"])

    def test_exception_can_win_over_parent(self):
        rs=[rule(x) for x in ["DOMAIN,special.example.cn,PROXY","DOMAIN-SUFFIX,cn,DIRECT","FINAL,PROXY"]]
        self.assertEqual(match(rs,domain="special.example.cn"),"PROXY")
        self.assertEqual(match(rs,domain="ordinary.example.cn"),"DIRECT")
        self.assertEqual(match(rs,domain="evilcn"),"PROXY")

    def test_telegram_overbroad_range_rejected(self):
        with self.assertRaisesRegex(ValueError,"bounds"):
            telegram_networks(["91.108.0.0/16","2001:b28:f23d::/48"])
        data=b"149.154.160.0/20\n149.154.164.0/22\n2001:b28:f23d::/48\n"
        self.assertEqual(len(parse(data,"cidr",2).networks),2)

    def test_upstream_parsers(self):
        d=parse(b"# comment\n.example.com\nonly.exact.test\n","domain-set",2)
        self.assertTrue(d.matches("a.example.com",None,None))
        self.assertFalse(d.matches("notexample.com",None,None))
        self.assertFalse(d.matches("sub.only.exact.test",None,None))
        a=parse(b"DOMAIN-SUFFIX,push.apple.com\nIP-CIDR,2403:300::/32,no-resolve\nUSER-AGENT,Maps*\n","rule-set",3)
        self.assertTrue(a.matches(None,ipaddress.ip_address("2403:300::1"),None))
        self.assertTrue(a.matches(None,None,"Maps/1.0"))
        for bad in (b"<html>bad</html>\n",b"FINAL,DIRECT\n",b"DOMAIN,test.example,DIRECT\n"):
            with self.assertRaises(ValueError): parse(bad,"rule-set",1)
