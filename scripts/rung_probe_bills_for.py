#!/usr/bin/env python3
"""S29C live-rung acceptance harness (card t_9de7c8fe).

Deterministic grader for owner FLUX-OUTPUT MEASUREMENT v2: sprint claims on the
/api/bills-for + /api/claims read layer must name LIVE-RUNG evidence
(via:"chain" + payee-leg materialization), not just green CI.

Verdicts:
  PASS               - via:"chain" AND every bill carries materialized payee legs[]
  RUNG_WIRED_NO_BILLS- via:"chain" but count:0 for probed addresses (wired, empty)
  RUNG_UNWIRED       - via:"none" (T-003 not yet landed on prod)
  FAIL               - schema drift / HTTP error / legs missing while count>0

Stdlib only. No secrets in payloads. Usage:
  python scripts/rung_probe_bills_for.py [--base URL] [--addresses a,b,c] [--out PATH]
"""
import argparse, datetime, json, re, sys, urllib.parse, urllib.request

ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
LEG_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
DEFAULT_BASE = "https://app.tandabill.world"
# zero address = schema probe; s29k lane address = the address T-003 must return real bills for
DEFAULT_ADDRS = [
    "0x0000000000000000000000000000000000000000",
    "0xA462682762816aE238e1aD9795CdCEBa809f44E2",
]
ROUTES = ("bills-for", "claims")
REQUIRED_KEYS = {"address", "bills", "count", "via"}
CLAIMS_KEYS = {"address", "claims", "count", "indexed"}


def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.6.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read(65536).decode("utf-8", "replace")
        return r.status, body, None
    except Exception as e:  # noqa: BLE001 - probe reports, never crashes
        return None, None, f"{type(e).__name__}: {e}"


def grade_route(route: str, addr: str, base: str):
    url = f"{base}/api/{route}?address={urllib.parse.quote(addr)}"
    status, body, err = get_json(url)
    res = {"route": route, "address": addr, "url": url, "http": status, "error": err}
    if err or status != 200:
        res.update(verdict="FAIL", keys=None, via=None, count=None)
        return res, url
    try:
        data = json.loads(body)
    except Exception as e:  # noqa: BLE001
        res.update(verdict="FAIL", error=f"json: {e}")
        return res, url
    keys = set(data)
    if route == "claims":
        # /api/claims carries its own rung shape: indexed:true = index rung live
        missing = CLAIMS_KEYS - keys
        via = data.get("indexed")
        bills = data.get("claims") or []
        count = data.get("count")
        legs_ok = None
        if missing:
            verdict = "FAIL"
            res["schema_missing"] = sorted(missing)
        elif not data.get("indexed"):
            verdict = "RUNG_UNWIRED"
        else:
            verdict = "PASS"
    else:
        missing = REQUIRED_KEYS - keys
        via = data.get("via")
        bills = data.get("bills") or []
        count = data.get("count")
        legs_ok = None
        if via == "none":
            verdict = "RUNG_UNWIRED"
        elif via == "chain":
            if count == 0 or not bills:
                verdict = "RUNG_WIRED_NO_BILLS"
            else:
                # payee-leg materialization: each bill needs legs[] of valid addresses
                def leg_addr_ok(leg):
                    if isinstance(leg, str):
                        return bool(LEG_RE.match(leg))
                    if isinstance(leg, dict):
                        cand = str(leg.get("payee") or leg.get("address") or "")
                        return bool(LEG_RE.match(cand))
                    return False

                legs_ok = all(
                    isinstance(b, dict)
                    and isinstance(b.get("legs"), list)
                    and b["legs"]
                    and all(leg_addr_ok(l) for l in b["legs"])
                    for b in bills
                )
                verdict = "PASS" if legs_ok else "FAIL"
        else:
            verdict = "FAIL"
    res.update(verdict=verdict, via=via, count=count, n_bills=len(bills), legs_materialized=legs_ok)
    return res, url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--addresses", default=",".join(DEFAULT_ADDRS))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    addrs = [x.strip() for x in a.addresses.split(",") if ADDR_RE.match(x.strip())]
    results = []
    for addr in addrs:
        for route in ROUTES:
            r, _ = grade_route(route, addr, a.base)
            results.append(r)
    verdicts = [r["verdict"] for r in results]
    if "FAIL" in verdicts:
        overall = "FAIL"
    elif all(v in ("PASS", "RUNG_WIRED_NO_BILLS") for v in verdicts):
        overall = "PASS" if "PASS" in verdicts else "RUNG_WIRED_NO_BILLS"
    else:
        overall = "RUNG_UNWIRED"
    doc = {
        "kind": "s29c-live-rung-acceptance",
        "card": "t_9de7c8fe",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base": a.base,
        "addresses_probed": addrs,
        "overall_verdict": overall,
        "results": results,
        "note": "T-003 acceptance: overall_verdict must reach PASS (via:chain + payee legs materialized) before bills-for sprint claims count (owner law v2).",
    }
    text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(text)
    return 0 if overall != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
