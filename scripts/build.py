import argparse
from pathlib import Path
from model import OUTPUT, compile_config, run_cases, require

def main():
    p = argparse.ArgumentParser(description="Build one Shadowrocket config without network access.")
    p.add_argument("--check", action="store_true")
    p.add_argument("--output", type=Path, default=OUTPUT)
    p.add_argument("--update-url")
    a = p.parse_args()
    config, rules = compile_config(update_url=a.update_url)
    n = run_cases(rules)
    if a.check:
        require(a.output.read_bytes() == config.encode(), f"{a.output} is stale; run scripts/build.py")
    else:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_bytes(config.encode())
    print(f"{a.output.name}: {len(rules)} rules, {n} offline routing cases passed.")

if __name__ == "__main__":
    main()
