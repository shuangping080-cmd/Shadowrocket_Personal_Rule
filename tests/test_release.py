import unittest
from verify_release import verify


class ReleaseTests(unittest.TestCase):
    def test_rejects_stale_response_and_wrong_update_url(self):
        url = "https://raw.githubusercontent.com/owner/repo/release/Shadowrocket.conf"
        expected = ("[General]\nupdate-url = " + url + "\n").encode()
        verify(expected, expected, url)
        with self.assertRaises(ValueError):
            verify(b"old config", expected, url)
        with self.assertRaises(ValueError):
            verify(b"[General]", b"[General]", url)
