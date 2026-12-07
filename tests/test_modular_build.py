import unittest
from model import OUTPUT, ROOT, compile_config, groups, module_catalog, read_json, run_cases


def parse_sections(text):
    sections = {}
    current = None
    for line in text.splitlines():
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return sections


class ModularBuildTests(unittest.TestCase):
    def test_profile_and_modules(self):
        profile, modules = module_catalog()
        self.assertEqual(profile["id"], "iphone-default")
        self.assertEqual(set(profile["enabled_modules"]), set(modules))
        self.assertEqual(len(profile["rule_order"]), 20)
        self.assertEqual(len(profile["proxy_group_order"]), 23)

    def test_baseline_sections_are_preserved(self):
        baseline = (ROOT / "tests/fixtures/v1.2.0-baseline.conf").read_text(encoding="utf-8")
        generated = compile_config()[0]
        old_sections = parse_sections(baseline)
        new_sections = parse_sections(generated)
        for section in ("General", "Proxy", "Proxy Group", "Rule", "Host"):
            with self.subTest(section=section):
                self.assertEqual(old_sections[section], new_sections[section])

    def test_expected_counts_and_routing(self):
        config, rules = compile_config()
        self.assertEqual(len(groups()), 23)
        self.assertEqual(len(rules), 468)
        sections = parse_sections(config)
        self.assertEqual(len([x for x in sections["General"] if x.strip()]), 17)
        self.assertEqual(len([x for x in sections["Host"] if x.strip()]), 8)
        self.assertGreaterEqual(run_cases(rules), 44)

    def test_build_is_deterministic_and_dist_is_current(self):
        first = compile_config()[0].encode("utf-8")
        second = compile_config()[0].encode("utf-8")
        self.assertEqual(first, second)
        self.assertEqual(OUTPUT.read_bytes(), first)

    def test_disabled_module_dependency_fails_closed(self):
        profile = read_json(ROOT / "config/profile.json")
        profile["enabled_modules"] = [x for x in profile["enabled_modules"] if x != "base"]
        with self.assertRaisesRegex(ValueError, "missing dependencies"):
            module_catalog(profile)


if __name__ == "__main__":
    unittest.main()
