import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from custom_registry import compile_template, extend, remote_rows
from model import profile_data, compile_config, groups, match

class TemplateTests(unittest.TestCase):
    def test_template_build_and_disable(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"Netflix-US.txt"
            p.write_text("[Module]\nname=Netflix-US\n[Proxy Group]\ntype=select\npolicies=US,DIRECT,REJECT\n default=US\n[Rule]\nnetflix.com\nnetflix.com\n",encoding="utf-8")
            mod,_=compile_template(p,{"US":"🇺🇸 美国节点","DIRECT":"DIRECT","REJECT":"REJECT"})
            self.assertEqual(len(mod["sections"][0]["rules"]),1)
            prof=extend(profile_data(),{mod["meta"]["id"]:mod})
            cfg,rules=compile_config(profile=prof)
            self.assertEqual(len(groups(prof)),24)
            self.assertEqual(match(rules,domain="www.netflix.com"),"Netflix-US")
            prof["enabled_modules"].remove(mod["meta"]["id"])
            self.assertEqual(compile_config(profile=prof)[0],compile_config()[0])

    def test_remote_snapshot(self):
        cache={}
        url="https://raw.githubusercontent.com/example/rules/main/netflix.list"
        with patch("update.head",return_value="a"*40),patch("update.get",return_value=b"DOMAIN-SUFFIX,netflix.com\n"):
            rows=remote_rows(url,"Netflix",cache)
        self.assertEqual(rows[0]["value"],"netflix.com")
        with patch("update.get",side_effect=AssertionError("network not expected")):
            self.assertEqual(remote_rows(url,"Netflix",cache),rows)

    def test_invalid_policy(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.txt"
            p.write_text("[Module]\nname=Bad\n[Proxy Group]\npolicies=ZZ\ndefault=ZZ\n[Rule]\nexample.com\n")
            with self.assertRaises(ValueError): compile_template(p,{"US":"US"})
