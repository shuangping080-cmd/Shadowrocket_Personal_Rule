"""Fetch validated snapshots and create reviewable local changes. Never publishes."""
import argparse
from console import heading, status, readable_warnings
import concurrent.futures
from dataclasses import dataclass
from datetime import datetime, timezone
from fnmatch import fnmatchcase
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from model import (COMMIT, LOCK, MANIFEST, OUTPUT, REMOTE, ROOT, compile_config, hostname,
                   match, matches_domain, read_json, require, rule, run_cases, source_url, telegram_networks, predicate, section_lines)
from predicates import leaves

@dataclass
class Parsed:
    exact: set
    suffix: set
    keywords: set
    networks: tuple
    agents: tuple
    entries: set

    def matches(self, domain, address, agent):
        if domain:
            labels = domain.split(".")
            if domain in self.exact or any(".".join(labels[i:]) in self.suffix for i in range(len(labels))):
                return True
            if any(word in domain for word in self.keywords): return True
        if address and any(address in network for network in self.networks): return True
        return bool(agent and any(fnmatchcase(agent, pat) for pat in self.agents))

def parse(data, fmt, minimum, report=False):
    raw = [x.strip() for x in data.decode("utf-8-sig").splitlines()
           if x.strip() and not x.lstrip().startswith(("#",";"))]
    require(len(raw) >= minimum, f"{fmt}: insufficient upstream entries: {len(raw)}")
    z = Parsed(set(), set(), set(), (), (), set())
    if fmt == "cidr":
        all_inputs = set(ipaddress.ip_network(x, strict=True) for x in raw)
        # Some official responses list a narrower network inside another.
        # Drop contained prefixes only; never aggregate neighboring ranges.
        effective = [n for n in all_inputs if not any(
            n != parent and n.version == parent.version and n.subnet_of(parent)
            for parent in all_inputs)]
        z.networks = tuple(telegram_networks([str(n) for n in effective]))
        z.entries = {str(n) for n in z.networks}
        return z
    networks, agents = [], []
    for x in raw:
        if fmt == "domain-set":
            is_suffix = x.startswith(".")
            name = hostname(x[1:] if is_suffix else x)
            (z.suffix if is_suffix else z.exact).add(name)
            z.entries.add(("." if is_suffix else "")+name)
        else:
            require(fmt=="rule-set",f"unknown format {fmt}")
            parts = x.split(",")
            k = parts[0]
            require(len(parts) in {2,3} and all(parts), f"invalid rule-set line: {x}")
            value = parts[1]
            require(len(parts)==2 or (k in {"IP-CIDR","IP-CIDR6"} and parts[2]=="no-resolve")
                    or (report and k=="IP-ASN" and parts[2]=="no-resolve"),
                    f"unexpected rule-set flags: {x}")
            if k in {"DOMAIN","DOMAIN-SUFFIX"}:
                (z.suffix if k=="DOMAIN-SUFFIX" else z.exact).add(hostname(value))
            elif k=="DOMAIN-KEYWORD":
                require(all(c.isalnum() or c in ".-_" for c in value), f"invalid keyword: {x}")
                z.keywords.add(value.lower())
            elif k in {"IP-CIDR","IP-CIDR6"}:
                # Legacy Apple feed uses IP-CIDR for both address families.
                networks.append(ipaddress.ip_network(value, strict=True))
            elif k=="USER-AGENT":
                require("[" not in value and "]" not in value, f"unexpected agent pattern: {x}")
                agents.append(value)
            elif report and k=="IP-ASN":
                require(value.isdecimal(), f"invalid ASN: {x}")
            else:
                raise ValueError(f"unsupported upstream rule (review required): {x}")
            z.entries.add(x)
    z.networks, z.agents = tuple(networks), tuple(agents)
    require(len(z.entries) >= minimum, "too few distinct upstream entries")
    return z

def get(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"Shadowrocket-Personal-Rules"}),timeout=16) as response:
                require(urlsplit(response.url).hostname==urlsplit(url).hostname,
                        f"unexpected upstream redirect {response.url}")
                data = response.read(4*1024*1024 + 1)
                require(len(data) <= 4*1024*1024, f"response too large: {url}")
                return data
        except OSError:
            if attempt==2: raise
            time.sleep(attempt+1)

def head(repo, branch):
    ref = "refs/heads/" + branch
    result = subprocess.check_output(["git", "ls-remote", "--exit-code", f"https://github.com/{repo}.git", ref],
                                     text=True, timeout=25).split()
    require(len(result)==2 and COMMIT.fullmatch(result[0]) and result[1]==ref, f"cannot resolve {repo}:{branch}")
    return result[0]

def candidate(name,d,rev):
    url=source_url(d,rev)
    data=get(url)
    parsed=parse(data,d["format"],d["min_count"],report=d["mode"]=="report-only")
    row={"url":url,"sha256":hashlib.sha256(data).hexdigest(),"count":len(parsed.entries)}
    if rev: row["commit"]=rev
    if d["format"]=="cidr": row["cidrs"]=[str(n) for n in sorted(parsed.networks,key=lambda n:(n.version,n))]
    return name,row,parsed

def pinned_entry(name,d,row,verify_sha=True):
    key,fresh,parsed=candidate(name,d,row.get("commit"))
    if verify_sha:
        require(fresh["sha256"]==row["sha256"] and fresh["count"]==row["count"],
                f"integrity mismatch for {name}; refresh Telegram only via an audited proposal")
        if d["format"]=="cidr":
            require(fresh["cidrs"]==row["cidrs"],"Telegram lock list differs from verified response")
    return key,parsed

def fetch_candidates(keys, defs):
    edges={(defs[k]["repo"],defs[k]["branch"]) for k in keys if "repo" in defs[k]}
    for key in keys: source_url(defs[key])
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        revs=dict(zip(edges,pool.map(lambda p:head(*p), edges)))
        calls=[pool.submit(candidate,k,defs[k],revs.get((defs[k].get("repo"),defs[k].get("branch")))) for k in keys]
        return {k:(row,data) for k,row,data in (f.result() for f in calls)}

def remotes(lock, defs, cache=None):
    cache=cache or {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        jobs={k:pool.submit(pinned_entry,k,defs[k],lock["sources"][k])
              for k in REMOTE if k not in cache}
        return {lock["sources"][k]["url"]: cache[k] if k in cache else jobs[k].result()[1] for k in REMOTE}

def cases_and_guards(lock,defs,cache=None):
    _,rules=compile_config(lock=lock)
    remote=remotes(lock,defs,cache)
    count=run_cases(rules,remote=remote)
    exclusions=read_json(MANIFEST).get("allowed_remote_shadows",{})
    probes=set()
    for item in rules:
        if item.kind == "FINAL": continue
        for leaf in leaves(predicate(item)):
            if leaf.kind in {"DOMAIN","DOMAIN-SUFFIX"}:
                probes.add(leaf.value)
                if leaf.kind=="DOMAIN-SUFFIX" and "." in leaf.value: probes.add("sr-test."+leaf.value)
    for domain in sorted(probes):
        bare=match(rules,domain=domain)
        online=match(rules,domain=domain,remote=remote)
        expected=exclusions.get(domain,exclusions.get(domain.removeprefix("sr-test."),bare))
        require(online==expected,
                f"remote rules changed {domain}: expected {expected}, got {online}; review the earlier match")
    return count

def check_online():
    defs=read_json(MANIFEST)["sources"]
    lock=read_json(LOCK)
    count=cases_and_guards(lock,defs)
    _, live, _ = candidate("Telegram-IP",defs["Telegram-IP"],None)
    old = lock["sources"]["Telegram-IP"]
    status = "live response equals the lock" if live["sha256"]==old["sha256"] else (
        "live response differs from the locked snapshot; use update.py to review the delta")
    print(f"Verified {len(REMOTE)} pinned remote sources and {count} routing cases; Telegram: {status}.")

def write_atomic(path,data):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)

def report_candidates(defs):
    names=[n for n,x in defs.items() if x["mode"]=="report-only"]
    _, rules = compile_config()
    for name,(row,p) in fetch_candidates(names,defs).items():
        wanted = "Spotify-V1" if name == "Social-Spotify" else "Social-HK"
        candidates = sorted(d for d in p.exact | p.suffix
                            if match(rules,domain=d) != wanted or
                            (d in p.suffix and match(rules,domain="sr-test."+d) != wanted))
        print(f"{name}: {row['count']} upstream entries; {len(candidates)} unmatched domain candidates (not applied).")
        for d in candidates[:20]: print("  +",d)


def update(args):
    definitions=read_json(MANIFEST)["sources"]
    old=read_json(LOCK) if LOCK.exists() else {"schema":1,"sources":{}}
    names=[k for k,d in definitions.items() if d["mode"]=="automatic" or
           (d["mode"]=="manual" and (args.bootstrap or k in args.manual))]
    if args.only:
        require(not args.bootstrap and not args.manual, "--only cannot combine with bootstrap/manual")
        names = [k for k in names if k in args.only]
    fresh=fetch_candidates(names,definitions)
    new=json.loads(json.dumps(old))
    details=[]
    for name,(row,data) in fresh.items():
        prev=old["sources"].get(name)
        if prev and prev["sha256"]==row["sha256"]:
            continue
        if prev:
            if definitions[name]["format"]=="cidr":
                baseline=set(prev["cidrs"])
                require(bool(baseline&data.entries), "all Telegram networks changed; review upstream manually")
            else:
                _,old_data=pinned_entry(name,definitions[name],prev)
                baseline=old_data.entries
            added,removed=data.entries-baseline,baseline-data.entries
            if name == "China":
                from model import section_lines
                glob=[rule(l) for l in section_lines("global")]
                for new_name in sorted(added):
                    host=new_name.lstrip(".")
                    for g in glob:
                        conflict=(g.kind=="DOMAIN-SUFFIX" and matches_domain(host,g.value)) or (
                            new_name.startswith(".") and matches_domain(g.value,host)) or host==g.value
                        require(not conflict, f"China proposal may shadow {g.value}: {new_name}")
            budget=max(7,int(len(baseline)*.25))
            require(len(added)+len(removed)<=budget,
                    f"{name}: large change (+{len(added)}/-{len(removed)}), inspect manually")
            details.append(f"- {name}: {prev['count']} → {row['count']} (+{len(added)} / -{len(removed)})")
            details.extend(f"  - {prefix} {x}" for prefix,vals in [("+",added),("-",removed)] for x in sorted(vals)[:24])
        else:
            details.append(f"- {name}: initialized {row['count']} entries")
        row["verified_date"]=datetime.now(timezone.utc).date().isoformat()
        new["sources"][name]=row
    compatible={n:data for n,(row,data) in fresh.items()
                if n in REMOTE and row["sha256"]==new["sources"][n]["sha256"]}
    count=cases_and_guards(new,definitions,compatible)
    cfg,_=compile_config(lock=new)
    message="\n".join(details) or "- No changed upstream data."
    if args.summary:
        args.summary.write_text("# Shadowrocket upstream proposal\n\n"+message+
                                f"\n\n{count} routing cases passed.\n",encoding="utf-8")
    print(message)
    print(f"{count} routing cases passed with pinned remote inputs.")
    if args.write or args.bootstrap:
        write_atomic(LOCK,(json.dumps(new,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode())
        write_atomic(OUTPUT,cfg.encode())
        print("Updated source lock and dist together after validation. Review Git diff before release.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true",help="write verified proposal to this checkout")
    p.add_argument("--summary",type=Path)
    p.add_argument("--bootstrap",action="store_true",help="initialize missing lock")
    p.add_argument("--manual",action="append",default=[],choices=["Apple-Push","Apple-Rules","Apple-Domains"])
    p.add_argument("--report-only",action="store_true",help="report unadopted social/Spotify domain candidates")
    p.add_argument("--only",action="append",choices=["China","Telegram-IP"],
                   help="review only a selected automatic source; default remains all automatic sources")
    a=p.parse_args()
    require(not (a.only and a.report_only), "--only cannot combine with --report-only")
    if a.bootstrap: require(not LOCK.exists(),"bootstrap cannot replace an existing lock")
    heading('Shadowrocket / Upstream sources')
    status('INFO', 'Apply mode' if a.write else 'Review mode; no lock changes')
    with readable_warnings():
        if a.report_only: report_candidates(read_json(MANIFEST)["sources"])
        else: update(a)

if __name__=="__main__":
    main()
