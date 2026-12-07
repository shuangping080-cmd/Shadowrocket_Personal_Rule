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
from menu import language, select_modules, tr

REQUIRED = {"base", "lan", "domestic", "global-fallback"}
LOCAL = ROOT / "profiles"

def selected_profile(name="iphone-default", enabled=None, registered=None):
    base = profile_data()
    if registered:
        from custom_registry import extend
        base = extend(base, registered)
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
    cases = read_json(ROOT / "config/routing_checks.json")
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

def interactive_selection(lang, registered=None):
    base = selected_profile(registered=registered)
    base, modules = module_catalog(base)
    descriptions = {k: v["meta"]["description" if lang=="zh" else "name"] for k,v in modules.items()}
    enabled = select_modules(base["module_order"], base["enabled_modules"], REQUIRED, descriptions, lang)
    return selected_profile(enabled=list(enabled), registered=registered)

def save_selection(name, profile, lang="en"):
    require(bool(re.fullmatch(r"[A-Za-z0-9_-]+", name)) and name != "iphone-default", "invalid custom profile name")
    LOCAL.mkdir(parents=True, exist_ok=True)
    path = LOCAL / (name + ".json")
    path.write_text(json.dumps({"schema_version":1,"id":name,"enabled_modules":profile["enabled_modules"]}, indent=2)+"\n", encoding="utf-8")
    status("OK", tr(lang,f"Saved profile: {path}",f"已保存 Profile：{path}"))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--interactive", action="store_true")
    p.add_argument("--lang", choices=["en","zh"], default="en")
    p.add_argument("--profile", default="iphone-default")
    p.add_argument("--enable", action="append", default=[], metavar="MODULE")
    p.add_argument("--disable", action="append", default=[], metavar="MODULE")
    p.add_argument("--output", type=Path)
    p.add_argument("--update-url")
    a = p.parse_args()
    require(not a.interactive or (a.profile == "iphone-default" and not a.disable), "interactive cannot combine with profile/disable")
    lang = language() if a.interactive else a.lang
    registered = {}
    if a.interactive or a.profile != "iphone-default" or a.enable:
        from custom_registry import discover
        registered = discover(write=not (a.dry_run or a.check))
        status("INFO", tr(lang,f"Custom modules: {len(registered)}",f"个人模块：{len(registered)}"))
        for module in registered.values():
            print("  + " + module["meta"]["name"])
    profile = interactive_selection(lang, registered) if a.interactive else selected_profile(a.profile, registered=registered)
    if a.enable:
        wanted = [x if x in profile["module_order"] else "custom-"+x.lower() for x in a.enable]
        require(set(wanted) <= set(profile["module_order"]), "unknown module")
        profile = selected_profile(enabled=list(set(profile["enabled_modules"])|set(wanted)), registered=registered)
    if a.disable:
        a.disable = [x if x in profile["module_order"] else "custom-"+x.lower() for x in a.disable]
        require(set(a.disable) <= set(profile["module_order"]), "unknown module")
        profile = selected_profile(enabled=[x for x in profile["enabled_modules"] if x not in a.disable], registered=registered)
    custom = a.interactive or a.profile != "iphone-default" or bool(a.disable) or bool(a.enable) or bool(registered) or set(profile["enabled_modules"]) != set(profile["module_order"])
    output = a.output or (ROOT / "dist/Shadowrocket-Custom.local.conf" if custom else OUTPUT)
    require(not custom or output.resolve() != OUTPUT.resolve(), "custom builds cannot overwrite the default distribution")
    require(not custom or a.update_url is None, "custom builds must not use the default release update URL")
    if a.interactive:
        heading(tr(lang,"Upstream lock comparison","上游锁定版本对比"))
        print(tr(lang,"Compare all five locked sources against upstream (not the client cache).",
                      "对比全部五个锁定来源与上游版本，不读取小火箭客户端缓存。"))
        if input(tr(lang,"Check upstream now? [Y/n] ","现在检查上游？[Y/n] ")).strip().lower() in {"","y","yes"}:
            subprocess.run([sys.executable, str(ROOT/"scripts/update.py"), "--all-locked", "--confirm", "--lang", lang], check=True)
    heading(tr(lang,"Shadowrocket / Build","Shadowrocket / 构建配置"))
    with readable_warnings():
        config, rules = compile_config(update_url=a.update_url, profile=profile)
        count, skipped = check_selected(rules, profile) if custom else (run_cases(rules), 0)
        if registered:
            for mid, module in registered.items():
                if mid not in profile["enabled_modules"]: continue
                for item in module["sections"][0]["rules"]:
                    kind, value = item["type"], item["value"]
                    query = {"ip": str(__import__("ipaddress").ip_network(value).network_address)} if kind.startswith("IP-CIDR") else {"domain":value if kind != "DOMAIN-KEYWORD" else value+".example.invalid"}
                    require(match(rules, **query)==item["policy"], f"custom route shadowed: {value}")
                    count += 1
    status("OK", tr(lang,"Structure, dependencies, policies and rule order","结构、依赖、策略及规则顺序验证通过"))
    status("OK", tr(lang,f"Offline routing cases: {count} passed",f"离线路由测试：{count} 项通过"))
    if custom: status("INFO", tr(lang,f"{skipped} cases skipped (disabled modules or online-only)",f"跳过 {skipped} 项（模块未启用或需在线数据）"))
    print(f"\n  {tr(lang,'Modules','模块')}  {len(profile['enabled_modules'])}/{len(profile['module_order'])}")
    print(f"  {tr(lang,'Proxy groups','策略组')}  {len(groups(profile))}")
    print(f"  {tr(lang,'Rules','规则')}  {len(rules)}")
    print(f"  {tr(lang,'Output','输出')}  {output}")
    if a.dry_run:
        for key in profile["enabled_modules"]: print(f"  + {key}")
        status("OK", tr(lang,"Preview only; no files written","仅预览，未写入文件"))
        return
    if a.check:
        require(output.is_file() and output.read_bytes() == config.encode("utf-8"), f"{output} is stale")
        status("OK", tr(lang,"Generated file is current","生成文件已是最新"))
        return
    if a.interactive:
        if input(tr(lang,"Build configuration? [Y/n] ","生成配置？[Y/n] ")).strip().lower() not in {"", "y", "yes"}: return
        name = input(tr(lang,"Save selection as profile (Enter to skip): ","保存为 Profile（回车跳过）：")).strip()
        if name: save_selection(name, profile, lang)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(config.encode("utf-8"))
    status("OK", tr(lang,"Configuration written","配置已生成"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        status("INFO", "Cancelled"); sys.exit(130)
    except (ValueError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        status("ERROR", str(exc)); sys.exit(1)
