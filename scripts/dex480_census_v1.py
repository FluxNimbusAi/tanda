"""480 DEX liquidity census v1 - solo recon (owner morning build, 2026-12-05).
Method: RPC eth_call ONLY (chain ground truth; no explorer, no memory addresses:
every candidate is verified by reading its symbol() back). Measures real slippage
for the Glass-Pipe-relevant pair USDC <-> WLD via Uniswap V3 quoter."""
import json, urllib.request

RPC = "https://worldchain-mainnet.g.alchemy.com/public"
def call(to, data, block="latest"):
    payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to, "data": data}, block]}
    req = urllib.request.Request(RPC, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if "error" in r: return None
    return r["result"]

def sel(sig):  # 4-byte selector via keccak would need deps; use precomputed KNOWN public selectors
    return selmap[sig]
selmap = {
    "symbol()": "0x95d89b41",
    "slot0()": "0x3850c7bd",
    "liquidity()": "0x1a686502",
    "token0()": "0x0dfe1629",  # placeholder fixed below
}
selmap["token0()"] = "0x0dfe1629"
# exact selectors (public, standard)
selmap.update({"token0()": "0x0dfe1629", "token1()": "0x49108bce",
               "getReserves()": "0x0902f1ac",
               "quoteExactInputSingle((address,address,uint24,uint256,uint160))": "0x23f52e30"})

CANDIDATES = {
    "WETH?": "0x4200000000000000000000000000000000000006",
    "USDC?": "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
    "WLD?":  "0x2cFc85d8E48F8EAB294be644d9E25C3030863003",
}
print("== token identity (symbol readback) ==")
for name, addr in CANDIDATES.items():
    raw = call(addr, selmap["symbol()"])
    sym = ""
    if raw and len(raw) > 138:
        hexpart = raw[138:]
        sym = bytes.fromhex(hexpart[:64]).decode(errors="replace").strip("\x00")
    print(f"  {addr} -> {sym!r}  (claimed {name})")
