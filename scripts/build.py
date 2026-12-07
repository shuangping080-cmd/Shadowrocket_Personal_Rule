"""Build a default or independently selected Shadowrocket profile."""
import argparse
import json
from pathlib import Path
import re
import sys
import subprocess
from copy import deepcopy
from model import ROOT, OUTPUT, compile_config, run_cases, require, module_catalog, groups, profile_data, read_json, match
from console import heading, status, readable_warnings

REQUIRED = {"base", "lan", "domestic", "global-fallback"}
LOCAL = ROOT / "profiles"

def selected_profile(name="iphone-default", enabled=None):
    base = profile_data()
    if name != base["id"]:
        require(bool(re.fullmatch(r"[A-Za-z0-9_-]+", name)), "invalid profile name")
        saved = read_json(LOCAL / (name + ".json"))
        require(saved.get("id") == name and saved.get("schema_version") == 1, "invalid saved profile")
        enabled = saved["enabled_modules"]
    result = deepcopy(base)
    if enabled is not None:
        require(isinstance(enabled, list) and len(enabled) == len(set(enabled)), "invalid module selection")
        require(set(enabled) <= set(base["module_order"]), "unknown module")
        require(REQUIRED <= set(enabled), "base, lan, domestic and global-fallback are required")
        result["enabled_modules"] = [x for x in base["module_order"] if x in enabled]
    module_catalog(result)
    return result

def check_selected(rules, profile):
    enabled = set(profile["enabled_modules"])
    cases = read_json(ROOT / "tests/routing_cases.json")
    passed = skipped = 0
    for case in cases:
        if case.get("requires_upstream") or case["module"] not in enabled:
            skipped += 1
            continue
        query = {k:v for k,v in case.items() if k in {"domain","ip","country","user_agent","protocol","dst_port"}}
        actual = match(rules, **query)
        require(actual == case["expected"], f"{query}: expected {case['expected']}, got {actual}")
        passed += 1
    return passed, skipped

def interactive_selection():
    base, modules = module_catalog()
    enabled = set(base["enabled_modules"])
    while True:
        heading("Shadowrocket / Select modules")
        for i, key in enumerate(base["module_order"], 1):
            mark = "x" if key in enabled else " "
            suffix = " (required)" if key in REQUIRED else ""
            print(f" {i:2}. [{mark}] {key}{suffix}")
        print("\n Enter numbers to toggle (e.g. 5,9), A=all, M=minimal, Enter=continue, Q=quit")
        choice = input(" > ").strip().lower()
        if not choice: break
        if choice == "q": raise KeyboardInterrupt
        if choice == "a": enabled = set(base["module_order"]); continue
        if choice == "m": enabled = set(REQUIRED); continue
        try:
            ids = [int(x.strip()) for x in choice.split(",")]
            if any(i < 1 or i > len(base["module_order"]) for i in ids): raise ValueError
        except ValueError:
            status("WARN", "Enter valid module numbers."); continue
        for i in ids:
            key = base["module_order"][i-1]
            if key in REQUIRED: status("INFO", f"{key} is required"); continue
            enabled.symmetric_difference_update({key})
    return selected_profile(enabled=list(enabled))

def save_selection(name, profile):
    require(bool(re.fullmatch(r"[A-Za-z0-9_-]+", name)) and name != "iphone-default", "invalid custom profile name")
    LOCAL.mkdir(parents=True, exist_ok=True)
    path = LOCAL / (name + ".json")
    path.write_text(json.dumps({"schema_version":1,"id":name,"enabled_modules":profile["enabled_modules"]}, indent=2)+"\n", encoding="utf-8")
    status("OK", f"Saved profile: {path}")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--interactive", action="store_true")
    p.add_argument("--profile", default="iphone-default")
    p.add_argument("--disable", action="append", default=[], metavar="MODULE")
    p.add_argument("--output", type=Path)
    p.add_argument("--update-url")
    a = p.parse_args()
    require(not a.interactive or (a.profile == "iphone-default" and not a.disable), "interactive cannot combine with profile/disable")
    profile = interactive_selection() if a.interactive else selected_profile(a.profile)
    if a.disable:
        require(set(a.disable) <= set(profile["module_order"]), "unknown module")
        profile = selected_profile(enabled=[x for x in profile["enabled_modules"] if x not in a.disable])
    custom = a.interactive or a.profile != "iphone-default" or bool(a.disable) or set(profile["enabled_modules"]) != set(profile["module_order"])
    output = a.output or (ROOT / "dist/Shadowrocket-Custom.local.conf" if custom else OUTPUT)
    require(not custom or output.resolve() != OUTPUT.resolve(), "custom builds cannot overwrite the default distribution")
    require(not custom or a.update_url is None, "custom builds must not use the default release update URL")
    if a.interactive:
        heading("Upstream sources")
        print("Optional: check the default upstream sources before building.")
        if input("Check upstream now? [y/N] ").strip().lower() == "y":
            subprocess.run([sys.executable, str(ROOT/"scripts/update.py")], check=True)
            if input("Apply reviewed update? [y/N] ").strip().lower() == "y":
                subprocess.run([sys.executable, str(ROOT/"scripts/update.py"), "--write"], check=True)
    heading("Shadowrocket / Build")
    with readable_warnings():
        config, rules = compile_config(update_url=a.update_url, profile=profile)
        count, skipped = check_selected(rules, profile) if custom else (run_cases(rules), 0)
    status("OK", "Structure, dependencies, policies and rule order")
    status("OK", f"Offline routing cases: {count} passed")
    if custom: status("INFO", f"{skipped} cases not applicable or require online sources; no online custom validation")
    print(f"\n  Modules      {len(profile['enabled_modules'])}/{len(profile['module_order'])}")
    print(f"  Proxy groups {len(groups(profile))}")
    print(f"  Rules        {len(rules)}")
    print(f"  Output       {output}")
    if a.dry_run:
        for key in profile["enabled_modules"]: print(f"  + {key}")
        status("OK", "Preview only; no files written")
        return
    if a.check:
        require(output.is_file() and output.read_bytes() == config.encode("utf-8"), f"{output} is stale")
        status("OK", "Generated file is current")
        return
    if a.interactive:
        if input("Build configuration? [Y/n] ").strip().lower() not in {"", "y", "yes"}: return
        name = input("Save selection as profile (Enter to skip): ").strip()
        if name: save_selection(name, profile)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(config.encode("utf-8"))
    status("OK", "Configuration written")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        status("INFO", "Cancelled"); sys.exit(130)
    except (ValueError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        status("ERROR", str(exc)); sys.exit(1)
