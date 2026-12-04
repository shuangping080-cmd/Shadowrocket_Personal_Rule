import argparse
import sys
import unittest
from model import OUTPUT, ROOT, compile_config, require, run_cases

def main():
    p = argparse.ArgumentParser(description="Validate sources, deterministic output and routing.")
    p.add_argument("--online", action="store_true", help="verify hashes and evaluate pinned upstream rule sets")
    a = p.parse_args()
    expected, rules = compile_config()
    require(OUTPUT.read_bytes() == expected.encode(), "generated config differs from sources")
    print(f"Static validation passed: {len(rules)} rules; {run_cases(rules)} routes.", flush=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        return 1
    if a.online:
        from update import check_online
        check_online()
    return 0

if __name__ == "__main__":
    sys.exit(main())
