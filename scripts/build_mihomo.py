"""Generate Mihomo regional proxy-group fragment from the shared alias index.

JSON output is valid YAML 1.2. This is a fragment, not a standalone routing config.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist/mihomo-regions.yaml"
URL = "https://www.gstatic.com/generate_204"


def build(provider="my-sub"):
    if not provider or not re.fullmatch(r"[A-Za-z0-9_.-]+", provider):
        raise ValueError("invalid provider name")
    aliases = json.loads((ROOT / "config/regions.json").read_text(encoding="utf-8"))
    patterns = {k: "(?:" + "|".join(v) + ")" for k, v in aliases.items()}
    result = []
    for key in (*patterns, "OTHER"):
        others = "(?i)(?:" + "|".join(v for k, v in patterns.items() if k != key) + ")"
        group = {
            "name": key + "-AUTO", "type": "url-test", "use": [provider],
            "filter": "(?i)" + patterns[key] if key in patterns else ".*",
            "exclude-filter": others, "url": URL, "interval": 600,
            "tolerance": 0, "timeout": 5000, "empty-fallback": "REJECT",
        }
        re.compile(group["filter"])
        re.compile(group["exclude-filter"])
        result.append(group)
    for key in ("HK", "SG", "US"):
        group = next(g for g in result if g["name"] == key + "-AUTO")
        result.append({k: v for k, v in {
            **group, "name": key + "-Stable", "type": "select",
            "proxies": ["REJECT"],
        }.items() if k not in {"url", "interval", "tolerance", "timeout"}})
    return {"proxy-groups": result}


def render(provider="my-sub"):
    return json.dumps(build(provider), ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", default="my-sub")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = render(args.provider).encode("utf-8")
    if args.check:
        if args.output.read_bytes() != data:
            raise SystemExit("Mihomo region fragment is stale")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)


if __name__ == "__main__":
    main()
