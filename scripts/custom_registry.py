"""Local template compiler. Official sources and profile are never modified."""
import configparser
import hashlib
import ipaddress
import json
import re
from pathlib import Path
from copy import deepcopy
from model import ROOT, require, hostname, read_json, rule, predicate, covers, profile_data, module_catalog

INPUT = ROOT / "custom"
CACHE = ROOT / "custom_modules"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
URL = re.compile(r"https://raw\.githubusercontent\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/([A-Za-z0-9_./-]+)")
TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"}

def read_template(path):
    text = path.read_text(encoding="utf-8-sig")
    require(len(text) <= 1024*1024, "template too large")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        require(data.get("schema_version")==1, "unsupported template schema")
        return data
    sections = {}
    section = None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#",";")): continue
        if line in {"[Module]","[Proxy Group]","[Rule]"}:
            section = line
            require(section not in sections, f"line {n}: duplicate section")
            sections[section] = [] if section=="[Rule]" else {}
        elif section == "[Rule]":
            sections[section].append(line)
        else:
            require(section is not None and "=" in line, f"line {n}: expected key=value")
            key, value = (x.strip() for x in line.split("=",1))
            require(key not in sections[section], f"line {n}: duplicate key")
            sections[section][key] = value
    require(set(sections)=={"[Module]","[Proxy Group]","[Rule]"}, "three sections required")
    m,g = sections["[Module]"],sections["[Proxy Group]"]
    require(m.get("enabled","true").lower() in {"true","false"}, "enabled must be true/false")
    return {"schema_version":1,"module":{"name":m.get("name"),"description":m.get("description",""),"enabled":m.get("enabled","true").lower()=="true"},
            "proxy_group":{"type":g.get("type","select"),"policies":[x.strip() for x in g.get("policies","").split(",")],"default":g.get("default")},
            "rules":sections["[Rule]"]}

def local_rule(line, policy, exact=False):
    parts = line.split(",")
    if len(parts)>1:
        require(len(parts)==2 or (len(parts)==3 and parts[2]=="no-resolve" and parts[0] in {"IP-CIDR","IP-CIDR6"}), "expected type,value (no policy)")
        kind,value = parts[:2]
        require(kind in TYPES, f"unsupported rule type: {kind}")
    else:
        value = line
        try:
            net = ipaddress.ip_network(value, strict=True)
        except ValueError:
            require("/" not in value and ":" not in value, "invalid IP/CIDR")
            kind = "DOMAIN" if exact else "DOMAIN-SUFFIX"
            if value.startswith("*."): value=value[2:]
            elif value.startswith("."): value=value[1:]; kind="DOMAIN-SUFFIX"
        else:
            kind = "IP-CIDR" if net.version==4 else "IP-CIDR6"
            value = str(net)
    if kind in {"DOMAIN","DOMAIN-SUFFIX"}:
        value = hostname(value)
        require("." in value, "domain must contain a dot")
    if kind in {"IP-CIDR","IP-CIDR6"}:
        net = ipaddress.ip_network(value, strict=True)
        require(net.prefixlen > 0, "catch-all CIDR forbidden")
        value = str(net)
    row = {"type":kind,"value":value,"policy":policy}
    if kind.startswith("IP-CIDR"): row["options"]=["no-resolve"]
    rule(",".join([kind,value,policy,*row.get("options",[])]))
    return row

def remote_rows(line, policy, snapshots, refresh=False):
    from update import head, get
    kind, url = line.split(",",1) if "," in line else ("AUTO",line)
    require(kind in {"AUTO","RULE-SET","DOMAIN-SET"}, "unsupported remote type")
    found = URL.fullmatch(url)
    require(found is not None, "only raw.githubusercontent.com HTTPS rule URLs supported")
    owner, repo, ref, path = found.groups()
    require(not {".",".."}.intersection(path.split("/")) and owner not in {".",".."} and repo not in {".",".."}, "invalid URL path")
    key = kind+","+url
    if key in snapshots and not refresh:
        item=snapshots[key]
        require(hashlib.sha256(item["content"].encode("utf-8")).hexdigest()==item["sha256"], "cached snapshot integrity mismatch")
        content=item["content"]
    else:
        commit=ref if re.fullmatch(r"[a-f0-9]{40}",ref) else head(owner+"/"+repo,ref)
        pinned=f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/{path}"
        content=get(pinned).decode("utf-8")
        snapshots[key]={"url":pinned,"sha256":hashlib.sha256(content.encode("utf-8")).hexdigest(),"content":content}
    rows=[]
    for n, raw in enumerate(content.splitlines(),1):
        value=raw.strip().lstrip("\ufeff")
        if not value or value.startswith(("#",";")): continue
        try:
            require(kind!="DOMAIN-SET" or "," not in value,"DOMAIN-SET expects domains")
            require(kind!="RULE-SET" or "," in value,"RULE-SET expects typed rules")
            rows.append(local_rule(value,policy,exact="," not in value))
        except ValueError as exc:
            raise ValueError(f"{url}:{n}: {exc}") from exc
    require(rows, "empty remote rule set")
    snapshots[key]["count"]=len(rows)
    return rows

def compile_template(path, aliases, snapshots=None, refresh=False):
    data=read_template(path)
    m,g=data["module"],data["proxy_group"]
    name=m.get("name")
    require(isinstance(name,str) and NAME.fullmatch(name), "invalid module name")
    require(type(m.get("enabled",True)) is bool,"enabled must be boolean")
    description=m.get("description","")
    require(isinstance(description,str) and not any(c in description for c in "\r\n\x1b"),"invalid description")
    require(g.get("type")=="select","only select groups supported")
    policies=g.get("policies")
    require(isinstance(policies,list) and policies and all(isinstance(p,str) and p in aliases for p in policies),"unknown or empty policies")
    require(len(set(policies))==len(policies) and g.get("default") in policies,"duplicate policies or invalid default")
    require(isinstance(data["rules"],list) and data["rules"],"empty rules")
    snapshots=deepcopy(snapshots or {})
    rows=[]
    for n,line in enumerate(data["rules"],1):
        require(isinstance(line,str),f"rule {n}: expected text")
        line=line.strip()
        if not line or line.startswith(("#",";")): continue
        try:
            if line.startswith(("https://","RULE-SET,","DOMAIN-SET,")):
                rows.extend(remote_rows(line,name,snapshots,refresh))
            else: rows.append(local_rule(line,name))
        except (ValueError,OSError) as exc:
            raise ValueError(f"{path.name}: rule {n}: {exc}") from exc
    unique={}
    for row in rows: unique[(row["type"],row["value"])]=row
    require(unique,"empty effective rules")
    mid="custom-"+name.lower()
    group={"id":mid,"name":name,"type":"select","proxies":[aliases[p] for p in policies],"options":[{"key":"policy-select-name","value":aliases[g["default"]]}]}
    meta={"schema_version":1,"id":mid,"name":name,"description":description,"enabled_by_default":m.get("enabled",True),"dependencies":["base"]}
    return {"meta":meta,"groups":[group],"sections":[{"id":mid,"label":name,"rules":list(unique.values())}]},snapshots

def discover(refresh=False, write=True):
    base, official=module_catalog()
    names={g["id"]:g["name"] for m in official.values() for g in m["groups"]}
    alias_ids=read_json(ROOT/"config/policy-aliases.json")
    aliases={k:names.get(v,v) for k,v in alias_ids.items()}
    registered={}
    reserved={x.casefold() for x in names.values()}|{"direct","proxy","reject","reject-drop"}
    paths=sorted((p for p in INPUT.iterdir() if p.is_file() and p.suffix.lower() in {".txt",".json"}),key=lambda p:p.name.casefold()) if INPUT.is_dir() else []
    for path in paths:
        cache=CACHE/(path.name+".snapshot.json")
        old=read_json(cache) if cache.is_file() else {}
        module,snapshots=compile_template(path,aliases,old,refresh)
        mid=module["meta"]["id"]
        require(mid not in registered and mid not in official and module["meta"]["name"].casefold() not in reserved,f"{path.name}: duplicate/reserved group")
        reserved.add(module["meta"]["name"].casefold())
        registered[mid]=module
        if write and snapshots!=old:
            CACHE.mkdir(parents=True,exist_ok=True)
            tmp=cache.with_suffix(".tmp")
            tmp.write_text(json.dumps(snapshots,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            tmp.replace(cache)
    return registered

def extend(profile, registered):
    p=deepcopy(profile)
    p["_custom_modules"]=registered
    for mid,m in registered.items():
        p["module_order"].append(mid)
        p["proxy_group_order"].append(mid)
        # Preserve all protected and remote official rule positions; custom rules
        # may replace only exact duplicates in ordinary Global when explicitly enabled.
        p["rule_order"].insert(p["rule_order"].index("global"),mid)
        if m["meta"]["enabled_by_default"]: p["enabled_modules"].append(mid)
    return p

def filter_global(rows, custom_rules):
    keys={(r.kind,r.value) for r in custom_rules}
    return [line for line in rows if (rule(line).kind,rule(line).value) not in keys]
