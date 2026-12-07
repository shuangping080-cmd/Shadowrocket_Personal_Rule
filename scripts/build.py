import argparse
from pathlib import Path
from model import OUTPUT, compile_config, run_cases, require, module_catalog, groups


def main():
    parser = argparse.ArgumentParser(description="Build the Shadowrocket iPhone profile from JSON modules.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="fail when the generated config is stale")
    modes.add_argument("--dry-run", action="store_true", help="validate and show the build plan without writing")
    parser.add_argument("--profile", default="iphone-default")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--update-url")
    args = parser.parse_args()

    config, rules = compile_config(update_url=args.update_url, profile_name=args.profile)
    count = run_cases(rules)
    profile, _ = module_catalog()
    group_count = len(groups())

    if args.dry_run:
        print(f"Profile: {profile['id']} ({profile['target']})")
        print("Enabled modules:")
        for module_id in profile["enabled_modules"]:
            print(f"  + {module_id}")
        print(f"Proxy groups: {group_count}")
        print(f"Rules: {len(rules)}")
        print(f"Offline routing cases: {count} passed")
        print(f"Output: {args.output}")
        return

    if args.check:
        require(args.output.is_file() and args.output.read_bytes() == config.encode("utf-8"),
                f"{args.output} is stale; run scripts/build.py")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(config.encode("utf-8"))
    print(f"{args.output.name}: {group_count} proxy groups, {len(rules)} rules, {count} offline routing cases passed.")


if __name__ == "__main__":
    main()
