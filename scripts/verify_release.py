"""Verify the actual public stable URL after publishing (bounded retries)."""
import argparse
import time
from pathlib import Path
from urllib.request import Request, urlopen
from model import stable_url


def verify(data, expected, url):
    if data != expected:
        raise ValueError("Downloaded stable configuration differs from the published asset")
    if ("update-url = " + url).encode() not in data:
        raise ValueError("Stable update-url is missing or incorrect")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", type=stable_url)
    p.add_argument("asset", type=Path)
    a = p.parse_args()
    expected = a.asset.read_bytes()
    for attempt in range(6):
        try:
            with urlopen(Request(a.url, headers={"User-Agent": "Shadowrocket release verification", "Cache-Control": "no-cache"}), timeout=15) as response:
                data = response.read(len(expected) + 1)
            verify(data, expected, a.url)
            print("Public stable URL verified byte-for-byte.")
            return
        except (OSError, ValueError) as error:
            print(f"Attempt {attempt + 1}/6: {error}", flush=True)
            if attempt == 5:
                raise
            time.sleep(10)


if __name__ == "__main__":
    main()
