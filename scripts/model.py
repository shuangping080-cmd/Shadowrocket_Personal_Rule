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
MANIFEST = ROOT / "upstream/sources.yaml"
LOCK = ROOT / "upstream/sources.lock.json"
OUTPUT = ROOT / "dist/Shadowrocket.conf"
SPECIAL = {"DIRECT", "PROXY", "REJECT", "REJECT-DROP"}
PLAN = [
    "LAN", "China-Override", "Overseas-Override", "China", "Apple",
    "Finance-HK", "Finance-Global", "AI-US", "Social-HK", "@Telegram-IP",
    "Spotify", "Privacy-Exception", "Privacy-WebRTC", "@China", "Global", "Fallback", "@Apple-Push",
    "@Apple-Rules", "@Apple-Domains", "Final",
]
# Preserve original relative order including GEOIP before legacy Apple supplements.
REMOTE = {
    "China": ("DOMAIN-SET", "DIRECT"),
    "Apple-Push": ("RULE-SET", "🍎 苹果推送"),
    "Apple-Rules": ("RULE-SET", "🍏 苹果服务"),
    "Apple-Domains": ("DOMAIN-SET", "🍏 苹果服务"),
}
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
    pattern = result
    for item in pattern.values():
        re.compile(item)
        require("," not in item, "group regex cannot contain an unescaped config delimiter")
    return pattern

def groups():
    p = regexes()
    rows = []
    for line in lines(ROOT / "config/ProxyGroup.conf"):
        if ",policy-regex-filter=@" in line:
            line, code = line.rsplit(",policy-regex-filter=@", 1)
            line += ",policy-regex-filter=" + p[code]
        rows.append(line)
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


def routing_rows(lock):
    for key in PLAN:
        if not key.startswith("@"):
            yield key, lines(ROOT / f"rules/{key}.list")
            continue
        key = key[1:]
        row = lock["sources"][key]
        if key == "Telegram-IP":
            yield key, [f"IP-CIDR{'6' if net.version == 6 else ''},{net},Social-HK,no-resolve"
                        for net in telegram_networks(row["cidrs"])]
        else:
            k, target = REMOTE[key]
            yield key, [f"{k},{row['url']},{target}"]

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

def compile_config(lock=None, update_url=None):
    manifest = read_json(MANIFEST)
    lock = validate_lock(read_json(LOCK) if lock is None else lock, manifest)
    group = groups()
    group_names = group_graph(group)
    general = lines(ROOT / "config/General.conf")
    general_keys = [asign(line)[0].lower() for line in general]
    require(len(general_keys)==len(set(general_keys)) and "update-url" not in general_keys, "invalid General keys")
    if update_url is not None:
        general.append("update-url = " + stable_url(update_url))
    host = lines(ROOT / "config/Host.conf")
    host_keys = [asign(line)[0] for line in host]
    require(len(host_keys)==len(set(host_keys)) and not any("_dns-sd" in k for k in host_keys), "duplicate or private Host data")
    for fragment in (general, group, host):
        require(not any(l.startswith("[") for l in fragment), "section injection is not allowed")
    version = (ROOT / "VERSION").read_text().strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+",version), "invalid VERSION")
    rows = list(routing_rows(lock))
    rules = validate_rules(rows, set(group_names) | SPECIAL, manifest)
    head = [f"# Shadowrocket-Personal-Rules v{version}", "# Generated; edit config/, rules/ and upstream/.",
            "# Candidate: device privacy/routing acceptance is pending; see docs/verification-v1.2.0.md.",
            "", "[General]", *general, "", "[Proxy]", "", "[Proxy Group]", *group, "", "[Rule]"]
    for name, values in rows:
        if values: head.extend(["# " + name, *values, ""])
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
    cases = read_json(ROOT / "tests/routing_cases.json")
    count = 0
    for entry in cases:
        if entry.get("requires_upstream") and remote is None: continue
        query = {k:v for k,v in entry.items() if k in {"domain","ip","country","user_agent","protocol","dst_port"}}
        got = match(rules, remote=remote, **query)
        require(got == entry["expected"], f"{query}: expected {entry['expected']}, got {got}")
        count += 1
    return count
