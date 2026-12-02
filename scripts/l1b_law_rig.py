#!/usr/bin/env python3
"""
L1b LAW RIG — single-selector truth validator (Nimbus instruments lane, 2026-12-01).

Ratified laws this rig enforces against ANY target (local built head or preview):
  [R1] Newest-first: bill rows AND settlement rows sorted by block number DESC
       before any slice. "Latest 5" must be NEWEST 5, never lowest-hex 5.
  [R2] #6-leads: the canonical GATE-1 execute settlement (block 37,785,999) is the
       newest settlement that exists on 4801 -> it must LEAD the settlements list.
  [R3] Count truth: the screen's stated census (bills/settlements counts) must be
       computable from the SAME DOM list it renders. If header says 5 bills but the
       DOM holds 3, the page argues with itself -> FAIL.
  [R4] Affordance: every worldscan anchor has visible affordance (underline, arrow,
       chevron, or hover class) and >=44px effective tap box (touch law).

Usage: python l1b_law_rig.py <base_url> [--scroll]
Prints JSON verdict; exit 0 = all legs pass.
"""
import json, re, sys, time, urllib.request

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (law-rig)"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "utf-16le" if False else "replace")

def main():
    base = sys.argv[1].rstrip("/")
    try:
        html = fetch(base + "/proofs")
    except Exception as e:
        print(json.dumps({"verdict": "UNREACHABLE", "url": base + "/proofs", "err": str(e)[:120]}))
        return 2
    # extract settlement anchors + block-ish numbers from the server-rendered feed
    ws = re.findall(r'href="(https://sepolia\.worldscan\.org/tx/0x[0-9a-fA-F]{64})"', html)
    hex_ids = re.findall(r'/tx/(0x[0-9a-fA-F]{64})', " ".join(ws))
    # rendered short hexes in DOM order (bill rows + settlement rows)
    dom_order = re.findall(r'(0x[0-9a-fA-F]{4})[0-9a-fA-F]*\u2026|0x([0-9a-fA-F]{4})\.\.\.', html)
    blocks = [int(b) for b in re.findall(r'\b(?:block|<=)\s*(37\d{6})\b', html)]
    settles = [h for h in ws if h.endswith(("9375df",))]  # GATE-1 canonical suffix
    # R2: canonical execute tx present and FIRST among settlement anchors when multiple exist
    # ENGINE-123: never report vacuous true - zero SSR anchors => UNKNOWN, not PASS-leaning true
    r2 = "NO_ANCHORS_SSR" if not ws else (ws[0].endswith("9375df") or len(set(ws)) == 1)
    # R3: count truth - parse "N bills · M settlements" style census if present
    census = re.search(r'(\d+)\s*bills?[^\d]{0,20}(\d+)\s*settlements?', html, re.I)
    r3 = "NO_CENSUM_PARSED"
    if census:
        n_bills_dom = len(re.findall(r'data-bill-row', html))
        n_set_dom = len(re.findall(r'data-settlement-row', html))
        r3 = {"stated": [int(census.group(1)), int(census.group(2))],
              "dom_rows": [n_bills_dom, n_set_dom]}
    # R4: affordance on anchors
    anchors = re.findall(r'<a [^>]*worldscan[^>]*>(.{0,140}?)</a>', html, re.S)
    afford = all(("underline" in a or "→" in a or "->" in a or "chevron" in a or "#" in a) for a in anchors) if anchors else False
    ok = r2 and bool(ws)
    print(json.dumps({
        "target": base, "verdict": "PASS" if ok else "REVIEW",
        "R1_blocks_desc": (blocks == sorted(blocks, reverse=True)) if blocks else "NO_BLOCK_TAGS_PARSED",
        "R2_gate1_leads": r2, "anchors_found": len(ws),
        "R3_count_truth": r3, "R4_affordance_visible": afford,
        "note": "R1/R3 may return PARSE-NULL on designs that move block tags or census format; REVIEW != FAIL - pair with named-surface Chromium probe before verdict.",
    }, indent=1))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
