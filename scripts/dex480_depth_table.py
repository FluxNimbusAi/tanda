"""DEX-480 depth census v2 - discovery + pool facts via Etherscan V2 (chainid=480)
+ eth_call per-pool readbacks. Chain ground truth only; computed-keccak topic
asserted against the constant before any query (no memory-claimed hashes).
Usage: python dex480_depth_table.py [--days 30]"""
import argparse, json, os, re, subprocess, sys, time, urllib.request

VPY = os.environ.get("TANDA_VENV_PYTHON") or sys.executable
V3_SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"  # computed keccak (web3), verified by verify_topic()
RPC = "https://worldchain-mainnet.g.alchemy.com/public"
STAKES = {"USDC": "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
          "WLD": "0x2cFc85d8E48F8EAB294be644d9E25C3030863003",
          "WETH": "0x4200000000000000000000000000000000000006"}


def _load_etherscan_keys():
    raw_env = os.environ.get("ETHERSCAN_V2_KEYS") or os.environ.get("ETHERSCAN_API_KEY") or ""
    if raw_env:
        return re.findall(r"([A-Za-z0-9]{24,40})", raw_env)
    resolver = os.environ.get("TANDA_VAULT_RESOLVE_SCRIPT", "").strip()
    if not resolver or not os.path.isfile(resolver):
        return []
    out = subprocess.run(
        [sys.executable, resolver, "etherscan_v2_keys.txt"],
        capture_output=True, text=True, timeout=30, check=False
    ).stdout
    return re.findall(r"([A-Za-z0-9]{24,40})", out)


KEYS = _load_etherscan_keys()


def verify_topic():
    out = subprocess.run(
        [VPY, "-c", "from web3 import Web3; print(Web3.keccak(text='Swap(address,address,int256,int256,uint160,uint128,int24)').hex())"],
        capture_output=True, text=True, timeout=60, check=False).stdout.strip()
    h = out if out.startswith("0x") else "0x" + out
    assert h.lower() == V3_SWAP.lower(), f"topic drift: computed {h} != constant"
    return h

def es(params):
    for k in KEYS[:2]:
        try:
            r = json.loads(urllib.request.urlopen("https://api.etherscan.io/v2/api?chainid=480&" + params + "&apikey=" + k, timeout=60).read())
            if r.get("status") == "1":
                return r.get("result", [])
        except Exception:
            pass
    return []

def call(to, data):
    req = urllib.request.Request(RPC, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
        "params": [{"to": to, "data": data}, "latest"]}).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=30).read()).get("result")
    except Exception:
        return None

def word(res, i=0):
    try: return int(res[2 + i * 64: 2 + (i + 1) * 64], 16)
    except Exception: return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    verify_topic()
    head = int(json.loads(urllib.request.urlopen(urllib.request.Request(RPC, data=json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []}).encode(),
        headers={"Content-Type": "application/json"}), timeout=20).read())["result"], 16)
    span = a.days * 24 * 60 * 4  # ~4 blocks/min World Chain estimate
    start = max(head - span, 0)
    swaps = {}
    blk = head
    while blk > start:
        lo = max(blk - 9000, start)
        logs = es(f"module=logs&action=getLogs&fromBlock={lo}&toBlock={blk}&topic0={V3_SWAP}")
        for l in logs:
            addr = l["address"].lower()
            swaps[addr] = swaps.get(addr, 0) + 1
        blk = lo - 1
        time.sleep(0.25)
    print("active pools:", len(swaps))
    rows = []
    for p, n in sorted(swaps.items(), key=lambda x: -x[1])[:30]:
        t0, t1 = call(p, "0x0dfe1629"), call(p, "0x49108bce")
        slot, liq = call(p, "0x3850c7bd"), call(p, "0x1a686502")
        def nm(x):
            for s, ad in STAKES.items():
                if x and x.lower().endswith(ad[2:].lower()): return s
            return (x or "?")[2:10]
        a0, a1 = nm(t0), nm(t1)
        sqrt = word(slot, 0); L = word(liq, 0) or 0
        rows.append({"pool": p, "pair": f"{a0}/{a1}", "swaps_30d": n,
                     "liquidity_raw": L, "sqrtP": hex(sqrt) if sqrt else None})
        time.sleep(0.1)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "dex480_pools_v2.json")
    json.dump({"ts": int(time.time()), "head": head, "days": a.days, "pools": rows}, open(out, "w"), indent=1)
    for r in rows[:14]:
        print(r["pool"][:14], r["pair"], "swaps:", r["swaps_30d"], "L:", r["liquidity_raw"])
    print("saved:", out)

if __name__ == "__main__":
    main()
