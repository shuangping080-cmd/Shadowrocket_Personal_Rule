import unittest
from build import selected_profile, check_selected
from model import compile_config, groups, match

class CustomProfileTests(unittest.TestCase):
    def test_spotify_disabled(self):
        p = selected_profile(enabled=[x for x in selected_profile()["enabled_modules"] if x != "spotify"])
        cfg, rules = compile_config(profile=p)
        self.assertNotIn("Spotify-V1", cfg)
        self.assertEqual(len(groups(p)), 22)
        self.assertEqual(match(rules, domain="api.spotify.com"), "🚀 节点选择")
        passed, skipped = check_selected(rules, p)
        self.assertEqual(passed, 70)
        self.assertEqual(skipped, 6)

    def test_required(self):
        with self.assertRaises(ValueError):
            selected_profile(enabled=["base"])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            selected_profile(enabled=["base","unknown"])
