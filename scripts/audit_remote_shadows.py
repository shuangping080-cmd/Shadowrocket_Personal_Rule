"""Report the two explicitly grandfathered China/global routing overlaps."""
import json
from model import LOCK, MANIFEST, compile_config, match, read_json
from update import remotes


def audit(lock, manifest, remote):
    _, rules = compile_config(lock=lock)
    china = lock["sources"]["China"]["url"]
    rows = []
    for domain, allowed in sorted(manifest["allowed_remote_shadows"].items()):
        for host in (domain, "sr-test." + domain):
            local = match(rules, domain=host, protocol="TCP", dst_port=443)
            online = match(rules, domain=host, protocol="TCP", dst_port=443, remote=remote)
            if online != allowed:
                raise ValueError(f"allowed overlap drifted: {host}: {online}")
            rows.append({"domain":host, "without_remote":local, "with_remote":online,
                         "allowed":allowed, "china_member":remote[china].matches(host,None,None)})
    return {"china_commit":lock["sources"]["China"]["commit"], "rows":rows,
            "boundary":"Domain-only TCP/443 model; not live DNS, GeoIP or Microsoft service validation."}


if __name__ == "__main__":
    lock, manifest = read_json(LOCK), read_json(MANIFEST)
    print(json.dumps(audit(lock,manifest,remotes(lock,manifest["sources"])),ensure_ascii=False,indent=2))
