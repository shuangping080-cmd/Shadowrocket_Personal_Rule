import unittest
from unittest.mock import patch
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from menu import select_modules, language

class MenuTests(unittest.TestCase):
    def test_keyboard_toggle_and_required(self):
        keys = iter([" ","down"," ","m","a","down"," ","enter"])
        with patch("menu.keyboard", return_value=nullcontext(lambda: next(keys))), redirect_stdout(StringIO()):
            result = select_modules(["base","ai","spotify"], {"base","ai","spotify"}, {"base"}, {}, "zh")
        self.assertEqual(result, {"base","ai"})

    def test_fallback_numbers(self):
        with patch("menu.keyboard", return_value=nullcontext(None)), patch("builtins.input", side_effect=["1,2",""]), redirect_stdout(StringIO()):
            result = select_modules(["base","ai"], {"base","ai"}, {"base"}, {}, "en")
        self.assertEqual(result, {"base"})

    def test_language_keyboard(self):
        keys = iter(["down","enter"])
        with patch("menu.keyboard", return_value=nullcontext(lambda: next(keys))), redirect_stdout(StringIO()):
            self.assertEqual(language(), "zh")
