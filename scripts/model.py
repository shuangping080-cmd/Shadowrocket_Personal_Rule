"""Offline Shadowrocket compiler and narrow first-match model (Python 3.10+)."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import ipaddress
import json
import re
import warnings
from functools import lru_cache
from predicates import (Predicate, split_top, parse_predicate, render, implies, may_overlap, evaluate, leaves)
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "config/profile.json"
MANIFEST = ROOT / "sources/manifest.json"
LOCK = ROOT / "sources/lock.json"
OUTPUT = ROOT / "dist/Shadowrocket.conf"
MODULES = ROOT / "modules"
SPECIAL = {"DIRECT", "PROXY", "REJECT", "REJECT-DROP"}
SAFE_GROUP = re.compile(r"^[^\[\],=\r\n]+$")
GROUP_OPTIONS = {"url", "interval", "tolerance", "timeout", "policy-regex-filter", "policy-select-name"}
DOMAIN_LABEL = re.compile(r"(?=.{1,63}$)[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
SHA256 = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")

def lines(path):
    return [s.strip() for s in path.read_text(encoding="utf-8-sig").splitlines()
            if s.strip() and not s.lstrip().startswith(("#", ";"))]

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(ok, text):
    if not ok:
        raise ValueError(text)


def profile_data():
    data = read_json(PROFILE)
    require(data.get("schema_version") == 1, "unsupported profile schema")
    require(data.get("target") == "shadowrocket", "profile target must be shadowrocket")
    return data


def module_catalog(profile=None):
    profile = profile_data() if profile is None else profile
    order = profile.get("module_order", [])
    enabled = profile.get("enabled_modules", [])
    require(order and len(order) == len(set(order)), "module_order must be non-empty and unique")
    require(len(enabled) == len(set(enabled)) and set(enabled) <= set(order), "invalid enabled_modules")
    modules = {}
    for module_id in order:
        if module_id in profile.get("_custom_modules", {}):
            modules[module_id] = profile["_custom_modules"][module_id]
            continue
        path = MODULES / module_id / "module.json"
        require(path.is_file(), f"missing module metadata: {module_id}")
        meta = read_json(path)
        require(meta.get("schema_version") == 1 and meta.get("id") == module_id,
                f"{module_id}: invalid module metadata")
        groups_file, rules_file = meta.get("proxy_groups_file"), meta.get("rules_file")
        for filename in (groups_file, rules_file):
            require(filename is None or (Path(filename).name == filename and filename.endswith(".json")),
                    f"{module_id}: unsafe module file path")
        group_data = read_json(path.parent / groups_file) if groups_file else {"schema_version": 1, "groups": []}
        rule_data = read_json(path.parent / rules_file) if rules_file else {"schema_version": 1, "sections": []}
        require(group_data.get("schema_version") == 1 and isinstance(group_data.get("groups"), list),
                f"{module_id}: invalid proxy-groups schema")
        require(rule_data.get("schema_version") == 1 and isinstance(rule_data.get("sections"), list),
                f"{module_id}: invalid rules schema")
        for group in group_data["groups"]:
            require(all(k in group for k in ("id", "name", "type", "proxies", "options")),
                    f"{module_id}: malformed proxy group")
            require(isinstance(group["proxies"], list) and isinstance(group["options"], list),
                    f"{module_id}: malformed proxy group candidates/options")
        for section in rule_data["sections"]:
            require(isinstance(section.get("id"), str) and isinstance(section.get("label"), str),
                    f"{module_id}: malformed rule section")
            require(("source" in section) != ("rules" in section),
                    f"{module_id}/{section.get('id')}: section must contain rules or one source")
        modules[module_id] = {
            "meta": meta, "groups": group_data["groups"], "sections": rule_data["sections"]
        }
    for module_id in enabled:
        deps = modules[module_id]["meta"].get("dependencies", [])
        require(set(deps) <= set(enabled),
                f"{module_id}: missing dependencies {sorted(set(deps) - set(enabled))}")
    all_group_ids = [g.get("id") for module in modules.values() for g in module["groups"]]
    all_section_ids = [s.get("id") for module in modules.values() for s in module["sections"]]
    require(None not in all_group_ids and len(all_group_ids) == len(set(all_group_ids)),
            "duplicate/empty proxy group id")
    require(None not in all_section_ids and len(all_section_ids) == len(set(all_section_ids)),
            "duplicate/empty rule section id")
    group_order, rule_order = profile.get("proxy_group_order", []), profile.get("rule_order", [])
    require(len(group_order) == len(set(group_order)) and set(group_order) == set(all_group_ids),
            "proxy_group_order must list every group id exactly once")
    require(len(rule_order) == len(set(rule_order)) and set(rule_order) == set(all_section_ids),
            "rule_order must list every section id exactly once")
    remote = profile.get("remote_sources", {})
    require(isinstance(remote, dict) and "Telegram-IP" in remote
            and remote["Telegram-IP"].get("type") == "CIDR",
            "Telegram-IP CIDR source definition is required")
    for key, row in remote.items():
        require(row.get("type") in {"DOMAIN-SET", "RULE-SET", "CIDR"}
                and isinstance(row.get("policy"), str), f"invalid remote source mapping: {key}")
    return profile, modules


_PROFILE = profile_data()
REMOTE = {key: (row["type"], row["policy"])
          for key, row in _PROFILE["remote_sources"].items() if row["type"] != "CIDR"}
PLAN = tuple(_PROFILE["rule_order"])

def hostname(value):
    value = value.rstrip(".").lower().encode("idna").decode("ascii")
    require(len(value) <= 253 and all(DOMAIN_LABEL.fullmatch(x) for x in value.split(".")),
            f"invalid hostname: {value}")
    return value

def stable_url(value):
    require(re.fullmatch(r"https://raw\.githubusercontent\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/release/Shadowrocket\.conf", value),
            "update-url must be the project's HTTPS GitHub release branch URL")
    return value

def source_url(d, commit=None):
    if "repo" not in d:
        require(d.get("url") == "https://core.telegram.org/resources/cidr.txt", "unexpected direct source URL")
        return d["url"]
    require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", d["repo"]), "invalid repo")
    require(re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", d["path"])
            and not {".", ".."}.intersection(d["path"].split("/")), "invalid source path")
    ref = commit or d["branch"]
    require(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", ref), "invalid source ref")
    return f"https://raw.githubusercontent.com/{d['repo']}/{ref}/{d['path']}"

def telegram_networks(items):
    networks = [ipaddress.ip_network(net, strict=True) for net in items]
    require(len(networks) == len(set(networks)), "duplicate Telegram CIDR")
    require(any(n.version == 4 for n in networks) and any(n.version == 6 for n in networks),
            "Telegram IPv4 and IPv6 must both be present")
    for i, net in enumerate(networks):
        require(net.is_global and not net.is_multicast and net.prefixlen >= (20 if net.version == 4 else 32),
                f"outside allowed Telegram prefix bounds: {net}")
        require(not any(net.version == p.version and net.overlaps(p) for p in networks[:i]),
                f"overlapping Telegram CIDRs: {net}")
    return networks

def validate_lock(lock, manifest):
    require(lock.get("schema") == 1, "unexpected lock schema")
    defs = manifest["sources"]
    for key in set(REMOTE) | {"Telegram-IP"}:
        row = lock["sources"][key]
        d = defs[key]
        require(SHA256.fullmatch(row["sha256"]), f"{key}: missing source SHA-256")
        require(row["count"] >= d["min_count"], f"{key}: insufficient entries")
        if "repo" in d:
            require(COMMIT.fullmatch(row["commit"]) and row["url"] == source_url(d, row["commit"]),
                    f"{key}: source must be an immutable commit URL")
        else:
            require(row["url"] == source_url(d), f"{key}: unexpected direct source")
            nets = telegram_networks(row["cidrs"])
            require(len(nets) == row["count"], "Telegram lock count mismatch")
    return lock

def regexes():
    pattern = {k: "(?:" + "|".join(tokens) + ")"
               for k, tokens in read_json(ROOT / "config/regions.json").items()}
    # Reject multi-region labels from every region; never silently choose an exit.
    result = {k: "(?i)^(?!.*(?:" + "|".join(v for key,v in pattern.items() if key != k)
              + ")).*" + v for k,v in pattern.items()}
    result["OTHER"] = "(?i)^(?!.*(?:" + "|".join(pattern.values()) + r")).*$"
    # Filter informational subscription entries in dynamic groups.
    notice = r"(?:剩余流量|流量剩余|距离下次重置|套餐到期|到期时间|订阅到期|官网[：:]|官方网址|remaining traffic|traffic left|expire date|expiration date|subscription expires)"
    result = {k: v.replace("(?i)^", "(?i)^(?!.*" + notice + ")", 1) for k, v in result.items()}
    result["GLOBAL"] = "(?i)^(?!.*" + notice + ").*$"
    pattern = result
    for item in pattern.values():
        re.compile(item)
        require("," not in item, "group regex cannot contain an unescaped config delimiter")
    return pattern

def groups(profile=None):
    profile, modules = module_catalog(profile)
    enabled = set(profile["enabled_modules"])
    found = {group["id"]: group for module_id, data in modules.items() if module_id in enabled
             for group in data["groups"]}
    filters = regexes()
    rows = []
    for group_id in profile["proxy_group_order"]:
        if group_id not in found:
            continue
        spec = found[group_id]
        fields = [spec["type"], *spec.get("proxies", [])]
        for option in spec.get("options", []):
            key = option["key"]
            value = filters[option["region"]] if "region" in option else option["value"]
            fields.append(f"{key}={value}")
        rows.append(f"{spec['name']} = {','.join(fields)}")
    return rows


@dataclass(frozen=True)
class Rule:
    kind: str
    value: str
    target: str
    options: tuple = ()

def rule(line):
    vals = split_top(line)
    k = vals[0]
    if k == "FINAL":
        require(len(vals) == 2 and bool(vals[1]), f"invalid FINAL: {line}")
        return Rule(k, "", vals[1])
    require(len(vals) >= 3, f"invalid rule fields: {line}")
    _, value, target, *options = vals
    require(not options or (options == ["no-resolve"] and k in {"IP-CIDR", "IP-CIDR6"}),
            f"unsupported options: {line}")
    pred = parse_predicate(k, value, hostname)
    # Canonical form also makes duplicate checks independent of whitespace.
    return Rule(k, render(pred).split(",", 1)[1], target, tuple(options))


@lru_cache(maxsize=8192)
def predicate(item):
    return parse_predicate(item.kind, item.value, hostname)


def _render_condition(item):
    if item["type"] == "AND":
        return "AND," + _render_and(item)
    return f"{item['type']},{item['value']}"


def _render_and(item):
    return "(" + ",".join("(" + _render_condition(child) + ")" for child in item["conditions"]) + ")"


def _render_rule_data(item):
    kind = item["type"]
    if kind == "FINAL":
        return f"FINAL,{item['policy']}"
    if kind == "AND":
        return f"AND,{_render_and(item)},{item['policy']}"
    return ",".join([kind, item["value"], item["policy"], *item.get("options", [])])


def _module_sections(profile=None):
    profile, modules = module_catalog(profile)
    enabled = set(profile["enabled_modules"])
    sections = {}
    for module_id, data in modules.items():
        if module_id in enabled:
            for section in data["sections"]:
                sections[section["id"]] = section
    return profile, sections


def section_lines(section_id):
    _, sections = _module_sections()
    require(section_id in sections, f"rule section is not enabled: {section_id}")
    return [_render_rule_data(item) for item in sections[section_id].get("rules", [])]


def routing_rows(lock, profile=None):
    profile, sections = _module_sections(profile)
    custom_rules = [rule(_render_rule_data(item)) for mid in profile.get("_custom_modules", {})
                    if mid in sections for item in sections[mid]["rules"]]
    for section_id in profile["rule_order"]:
        if section_id not in sections:
            continue
        section = sections[section_id]
        if "source" in section:
            source_id = section["source"]
            row = lock["sources"][source_id]
            if source_id == "Telegram-IP":
                policy = profile["remote_sources"][source_id]["policy"]
                yield section["label"], [
                    f"IP-CIDR{'6' if net.version == 6 else ''},{net},{policy},no-resolve"
                    for net in telegram_networks(row["cidrs"])
                ]
            else:
                spec = profile["remote_sources"][source_id]
                kind, policy = spec["type"], spec["policy"]
                yield section["label"], [f"{kind},{row['url']},{policy}"]
        else:
            values = [_render_rule_data(item) for item in section["rules"]]
            if section_id == "global" and custom_rules:
                from custom_registry import filter_global
                values = filter_global(values, custom_rules)
            yield section["label"], values


def general_lines():
    data = read_json(ROOT / "config/general.json")
    require(data.get("schema_version") == 1 and isinstance(data.get("settings"), list),
            "invalid General JSON schema")
    rows = data["settings"]
    require(all(isinstance(row.get("key"), str) and isinstance(row.get("value"), str) for row in rows),
            "General keys and values must be strings")
    keys = [row["key"].lower() for row in rows]
    require(len(keys) == len(set(keys)), "duplicate General keys")
    return [f"{row['key']} = {row['value']}" for row in rows]


def host_lines():
    data = read_json(ROOT / "config/hosts.json")
    require(data.get("schema_version") == 1 and isinstance(data.get("hosts"), list),
            "invalid Host JSON schema")
    rows = data["hosts"]
    require(all(isinstance(row.get("host"), str) and isinstance(row.get("value"), str) for row in rows),
            "Host keys and values must be strings")
    keys = [row["host"] for row in rows]
    require(len(keys) == len(set(keys)) and not any("_dns-sd" in key for key in keys),
            "duplicate or private Host data")
    return [f"{row['host']} = {row['value']}" for row in rows]


def asign(line):
    left, sep, right = line.partition("=")
    require(bool(sep) and bool(left.strip()) and bool(right.strip()), f"invalid key=value: {line}")
    return left.strip(), right.strip()

def group_graph(group_lines):
    specs = {}
    for line in group_lines:
        name, raw = asign(line)
        require(SAFE_GROUP.fullmatch(name) and name not in SPECIAL and name not in specs, f"duplicate or reserved group: {name}")
        typ, *fields = raw.split(",")
        require(typ in {"select","url-test"} and bool(fields), f"unexpected group type: {name}")
        candidates, options = [], {}
        for x in fields:
            if "=" in x:
                k, v = asign(x)
                require(k in GROUP_OPTIONS and k not in options, f"{name}: invalid option {k}")
                options[k] = v
                if k == "policy-regex-filter":
                    re.compile(v)
                elif k == "url":
                    require(urlsplit(v).scheme in {"http", "https"} and bool(urlsplit(v).netloc), f"{name}: invalid probe URL")
                elif k in {"interval","tolerance","timeout"}:
                    require(v.isdecimal(), f"{name}: invalid numeric option")
            else:
                candidates.append(x)
        require(len(candidates) == len(set(candidates)), f"{name}: duplicate candidate")
        if "policy-select-name" in options:
            require(options["policy-select-name"] in candidates, f"{name}: default policy not in candidates")
        require(candidates or ("policy-regex-filter" in options and typ == "url-test"), f"{name}: no explicit or dynamic candidates")
        specs[name] = candidates
    def visit(name, path):
        require(name not in path, f"cycle in proxy groups: {path + (name,)}")
        for candidate in specs[name]:
            require(candidate in set(specs) | SPECIAL, f"{name}: unknown group {candidate}")
            if candidate in specs: visit(candidate, path + (name,))
    for key in specs: visit(key, ())
    return specs

def matches_domain(value, suffix):
    return value == suffix or value.endswith("." + suffix)

def covers(earlier, later):
    if earlier.kind == "FINAL": return True
    if later.kind == "FINAL": return False
    return implies(predicate(earlier), predicate(later))


def validate_rules(rows, allowed, manifest):
    seen = {}
    previous = []
    uncertain = []
    for file, rs in rows:
        for line in rs:
            obj = rule(line)
            require(obj.target in allowed, f"{file}: unknown policy {obj.target}")
            key = (obj.kind, obj.value)
            require(key not in seen, f"{file}: duplicate or conflicting {key}; prior section {seen.get(key)}")
            seen[key] = file
            if file in {"China-Override","Overseas-Override"}:
                require(obj.kind == "DOMAIN" and "." in obj.value and (obj.target == "DIRECT") == (file == "China-Override"),
                        f"{file}: expected an exact domain and the appropriate policy")
            if file == "AI-US":
                require(not (obj.kind == "DOMAIN-SUFFIX" and obj.value in manifest["ai_exclude_broad_suffix"]),
                        f"AI must not take over shared suffix {obj.value}")
                require(obj.kind in {"DOMAIN","DOMAIN-SUFFIX"}, "AI policy must be domain-scoped")
            for prior, where in previous:
                if prior.target != obj.target and covers(prior, obj):
                    raise ValueError(f"{file}: {line} is shadowed by {where}: {prior.kind},{prior.value},{prior.target}")
                if prior.target != obj.target and "AND" in {prior.kind, obj.kind} and prior.kind != "FINAL" and obj.kind != "FINAL":
                    if may_overlap(predicate(prior), predicate(obj)) and not covers(prior, obj):
                        uncertain.append(f"{where} -> {file}")
                if prior.kind == obj.kind and obj.kind in {"IP-CIDR", "IP-CIDR6"}:
                    a, b = ipaddress.ip_network(prior.value), ipaddress.ip_network(obj.value)
                    require(not a.overlaps(b), f"{file}: IP overlap {prior.value} vs {obj.value}")
            previous.append((obj, file))
    require(sum(r.kind == "FINAL" for r,_ in previous) == 1 and previous[-1][0].kind == "FINAL", "one last FINAL is required")
    if uncertain:
        warnings.warn(f"{len(uncertain)} partial/unproven logical overlaps; first-match order matters. "
                      "DNS/GeoIP/remote membership and runtime cannot be fully proved statically. "
                      + "; ".join(sorted(set(uncertain))[:6]) + "; see docs/privacy.md",
                      RuntimeWarning, stacklevel=2)
    return [r for r,_ in previous]

def compile_config(lock=None, update_url=None, profile_name=None, profile=None):
    profile, _ = module_catalog(profile)
    if profile_name is not None:
        require(profile_name == profile["id"], f"unknown profile: {profile_name}")
    manifest = read_json(MANIFEST)
    lock = validate_lock(read_json(LOCK) if lock is None else lock, manifest)
    group = groups(profile)
    group_names = group_graph(group)
    general = general_lines()
    general_keys = [asign(line)[0].lower() for line in general]
    require(len(general_keys) == len(set(general_keys)) and "update-url" not in general_keys,
            "invalid General keys")
    if update_url is not None:
        general.append("update-url = " + stable_url(update_url))
    host = host_lines()
    for fragment in (general, group, host):
        require(not any(line.startswith("[") for line in fragment), "section injection is not allowed")
    version = (ROOT / "VERSION").read_text().strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "invalid VERSION")
    rows = list(routing_rows(lock, profile))
    rules = validate_rules(rows, set(group_names) | SPECIAL, manifest)
    head = [f"# Shadowrocket-Personal-Rules v{version}",
            "# Generated from JSON modules; edit config/, modules/ and sources/.",
            "# iPhone profile; preserve first-match rule order.",
            "", "[General]", *general, "", "[Proxy]", "", "[Proxy Group]", *group, "", "[Rule]"]
    for name, values in rows:
        if values:
            head.extend(["# " + name, *values, ""])
    head.extend(["[Host]", *host, ""])
    return "\n".join(head), rules


def match(rules, *, domain=None, ip=None, country=None, remote=None, user_agent=None,
          protocol=None, dst_port=None):
    domain = hostname(domain) if domain else None
    address = ipaddress.ip_address(ip) if ip else None
    require(protocol is None or protocol in {"UDP", "TCP"}, "query protocol must be UDP/TCP")
    require(dst_port is None or (type(dst_port) is int and 1 <= dst_port <= 65535), "invalid query port")
    for item in rules:
        if item.kind == "FINAL" or evaluate(predicate(item), domain, address, country,
                                              protocol, dst_port, remote or {}, user_agent):
            return item.target
    raise ValueError("no FINAL match")


def run_cases(rules, remote=None):
    cases = read_json(ROOT / "config/routing_checks.json")
    count = 0
    for entry in cases:
        if entry.get("requires_upstream") and remote is None: continue
        query = {k:v for k,v in entry.items() if k in {"domain","ip","country","user_agent","protocol","dst_port"}}
        got = match(rules, remote=remote, **query)
        require(got == entry["expected"], f"{query}: expected {entry['expected']}, got {got}")
        count += 1
    return count
