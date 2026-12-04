"""Bounded Shadowrocket AND grammar and conservative predicate reasoning.

No OR/NOT implementation: they are not needed by this configuration.
Unknown syntax is rejected, never silently skipped.
"""
from dataclasses import dataclass
import ipaddress
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def split_top(text):
    require(isinstance(text, str) and 0 < len(text) <= 8192, "invalid rule length")
    require(not any(c in text for c in "\r\n\x00[]"), "configuration injection")
    depth, start, out = 0, 0, []
    for i, c in enumerate(text):
        if c == "(":
            depth += 1
            require(depth <= 18, "expression nesting limit")
        elif c == ")":
            depth -= 1
            require(depth >= 0, "unbalanced parentheses")
        elif c == "," and depth == 0:
            out.append(text[start:i].strip())
            start = i + 1
    require(depth == 0, "unbalanced parentheses")
    out.append(text[start:].strip())
    require(all(out), "empty expression field")
    return out


def unwrap(text):
    require(text.startswith("(") and text.endswith(")"), "expected parenthesized expression")
    # The enclosing pair must span the whole field, not just its ends.
    split_top(text)
    depth = 0
    for i, c in enumerate(text):
        depth += (c == "(") - (c == ")")
        require(depth != 0 or i == len(text) - 1, "extra expression wrapper")
    return text[1:-1]


def ports(value):
    require(re.fullmatch(r"[0-9]{1,5}(?:-[0-9]{1,5})?", value), "invalid destination port")
    lo, *tail = map(int, value.split("-"))
    hi = tail[0] if tail else lo
    require(1 <= lo <= hi <= 65535, "destination port range outside 1..65535")
    return lo, hi


@dataclass(frozen=True)
class Predicate:
    kind: str
    value: str
    children: tuple = ()


def parse_predicate(kind, value, hostname, depth=0, nested=False):
    require(depth <= 8, "expression nesting limit")
    if kind == "AND":
        fields = split_top(unwrap(value))
        require(2 <= len(fields) <= 16, "AND needs 2..16 operands")
        children = []
        for field in fields:
            pair = split_top(unwrap(field))
            require(len(pair) == 2, "predicate must have exactly two fields")
            children.append(parse_predicate(*pair, hostname, depth + 1, True))
        p = Predicate(kind, "", tuple(children))
        atoms = leaves(p)
        for i, a in enumerate(atoms):
            require(not any(disjoint(a, b) for b in atoms[:i]), "unsatisfiable AND expression")
        return p
    require(kind in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6",
                     "GEOIP", "PROTOCOL", "DST-PORT", "DOMAIN-SET", "RULE-SET"},
            f"unsupported predicate type: {kind}")
    require(not any(c in value for c in "(),\r\n[]\x00"), "invalid predicate value")
    if nested:
        require(kind not in {"DOMAIN-SET", "RULE-SET"}, "remote sets are top-level only")
    if kind in {"DOMAIN", "DOMAIN-SUFFIX"}:
        require(hostname(value) == value, "noncanonical hostname")
    elif kind == "DOMAIN-KEYWORD":
        require(re.fullmatch(r"[a-z0-9._-]+", value), "invalid domain keyword")
    elif kind in {"IP-CIDR", "IP-CIDR6"}:
        n = ipaddress.ip_network(value, strict=True)
        require(n.version == (6 if kind == "IP-CIDR6" else 4), "wrong CIDR family")
    elif kind == "GEOIP":
        require(re.fullmatch(r"[A-Z]{2}", value), "invalid GEOIP")
    elif kind == "PROTOCOL":
        require(nested and value in {"UDP", "TCP"}, "PROTOCOL requires nested UDP/TCP")
    elif kind == "DST-PORT":
        ports(value)
    else:
        require(re.fullmatch(r"https://raw\.githubusercontent\.com/[^/]+/[^/]+/[a-f0-9]{40}/[A-Za-z0-9./_-]+", value),
                "mutable or unsupported external rule")
    return Predicate(kind, value)


def render(p):
    if p.kind == "AND":
        return "AND,(" + ",".join("(" + render(c) + ")" for c in p.children) + ")"
    return p.kind + "," + p.value


def leaves(p):
    return [a for child in p.children for a in leaves(child)] if p.kind == "AND" else [p]


def suffix(value, parent):
    return value == parent or value.endswith("." + parent)


def atom_covers(a, b):
    if a == b:
        return True
    if a.kind == "DOMAIN-SUFFIX":
        return b.kind in {"DOMAIN", "DOMAIN-SUFFIX"} and suffix(b.value, a.value)
    if a.kind == "DOMAIN-KEYWORD":
        return b.kind in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"} and a.value in b.value
    if a.kind == b.kind == "DST-PORT":
        x, y = ports(a.value), ports(b.value)
        return x[0] <= y[0] <= y[1] <= x[1]
    if a.kind == b.kind and a.kind in {"IP-CIDR", "IP-CIDR6"}:
        return ipaddress.ip_network(b.value).subnet_of(ipaddress.ip_network(a.value))
    return False


def implies(earlier, later):
    # Every restriction in earlier must follow from at least one later atom.
    return all(any(atom_covers(a, b) for b in leaves(later)) for a in leaves(earlier))


def disjoint(a, b):
    if a.kind == b.kind and a.kind in {"PROTOCOL", "GEOIP", "DOMAIN"}:
        return a.value != b.value
    if a.kind == b.kind == "DST-PORT":
        x, y = ports(a.value), ports(b.value)
        return x[1] < y[0] or y[1] < x[0]
    if a.kind in {"DOMAIN", "DOMAIN-SUFFIX"} and b.kind in {"DOMAIN", "DOMAIN-SUFFIX"}:
        return not (suffix(a.value, b.value) or suffix(b.value, a.value))
    if a.kind in {"IP-CIDR", "IP-CIDR6"} and b.kind in {"IP-CIDR", "IP-CIDR6"}:
        x, y = ipaddress.ip_network(a.value), ipaddress.ip_network(b.value)
        return x.version != y.version or not x.overlaps(y)
    return False


def may_overlap(a, b):
    return not any(disjoint(x, y) for x in leaves(a) for y in leaves(b))


def evaluate(p, domain, address, country, protocol, dst_port, remote, user_agent):
    if p.kind == "AND":
        return all(evaluate(c, domain, address, country, protocol, dst_port, remote, user_agent) for c in p.children)
    k, v = p.kind, p.value
    if k == "DOMAIN": return bool(domain and domain == v)
    if k == "DOMAIN-SUFFIX": return bool(domain and suffix(domain, v))
    if k == "DOMAIN-KEYWORD": return bool(domain and v in domain)
    if k in {"IP-CIDR", "IP-CIDR6"}: return bool(address and address in ipaddress.ip_network(v))
    if k == "GEOIP": return bool(country and v == country)
    if k == "PROTOCOL": return protocol == v
    if k == "DST-PORT": return dst_port is not None and ports(v)[0] <= dst_port <= ports(v)[1]
    if k in {"DOMAIN-SET", "RULE-SET"}:
        return v in remote and remote[v].matches(domain, address, user_agent)
    raise ValueError(f"unimplemented predicate: {k}")
