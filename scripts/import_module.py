"""Scan local templates and cache verified remote snapshots."""
import argparse
from custom_registry import discover
from console import status
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--refresh",action="store_true",help="fetch new remote snapshots")
    p.add_argument("--check",action="store_true",help="do not write cache")
    p.add_argument("--scan",action="store_true")
    p.add_argument("--list",action="store_true")
    a=p.parse_args()
    modules=discover(refresh=a.refresh,write=not (a.check or a.list))
    for mid,m in modules.items():
        status("OK",f"{m['meta']['name']}: {len(m['sections'][0]['rules'])} rules ({mid})")
    print(f"Custom modules: {len(modules)}")
if __name__=="__main__":
    try: main()
    except (ValueError,OSError,KeyError,TypeError) as exc:
        status("ERROR",str(exc))
        raise SystemExit(1)
