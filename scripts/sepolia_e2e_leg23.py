#!/usr/bin/env python3
"""SEPOLIA-E2E-LEG23 (t_f0f1255e): live legs 2-4 on 4801 against funded lane.
Recipe = proofs/ENGINE101_FORK_REHEARSAL_20261129.json. No secrets printed."""
import json, os, time, re, glob, hashlib, subprocess, sys, urllib.request
from eth_account import Account
from eth_hash.auto import keccak

RPC = ["https://worldchain-sepolia.g.alchemy.com/public", "https://4801.rpc.thirdweb.com"]
UA = {"Content-Type": "application/json", "User-Agent": "curl/8.7.1"}

def rpc(method, params, u=None, tries=4):
    last = None
    for i in range(tries):
        try:
            url = u or RPC[i % len(RPC)]
            req = urllib.request.Request(url, data=json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(), headers=UA)
            r = json.loads(urllib.request.urlopen(req, timeout=25).read())
            if "result" in r:
                return r["result"]
            last = r.get("error", {}).get("message", "rpc-error")[:200]
        except Exception as e:
            last = str(e)[:200]
        time.sleep(2)
    raise RuntimeError("rpc %s failed: %s" % (method, last))

def call(to, data, frm=None):
    tx = {"to": to, "data": data}
    if frm:
        tx["from"] = frm
    return rpc("eth_call", [tx, "latest"])

def sel(sig):
    return "0x" + keccak(text=sig).hex()[:8]

def padw(x):
    return x[2:].rjust(64, "0") if isinstance(x, str) and x.startswith("0x") else format(x, "064x")

def addrw(a):
    return "000000000000000000000000" + a.lower()[2:]

SEC = os.path.expanduser("~/.hermes-secrets")
def vault(p):
    txt = open(p, encoding="utf-8").read()
    if not txt.startswith("VAULT-MOVED"):
        return txt
    m = re.search(r"handle:\s*(vault_[0-9a-f]+)", txt)
    if not m:
        raise RuntimeError("stub without handle")
    return subprocess.run([sys.executable, os.path.join(SEC, "vault_resolve.py"), m.group(1)],
                          capture_output=True, check=True).stdout.decode()

k = vault(os.path.join(SEC, "testnet_signer.key")).strip()
k = k if k.startswith("0x") else "0x" + k
signer = Account.from_key(k)
LANE = signer.address
assert LANE.lower() == "0xa462682762816ae238e1ad9795cdceba809f44e2", "SIGNER MISMATCH: derived %s" % LANE

USDC = "0x66145f38cBAC35Ca6F1Dfb4914dF98F1614aeA88"
FACTORY = "0x010872d47bd7bb001037577a15d090556bfd24c3"
PERMIT2 = "0x000000000022D473030F116dDEE9F6B43aC78BA3"
MAX160 = 2**160 - 1
FUND = 5_000_000  # 5 USDC, exact fork-proven amount

print("STEP: chainId guard (both RPCs == 4801 before touching nonce)")
for u in RPC:
    cid = int(rpc("eth_chainId", [], u), 16)
    assert cid == 4801, "chainId gate fail %s -> %d" % (u, cid)

wei = int(rpc("eth_getBalance", [LANE, "latest"]), 16)
usdc = int(call(USDC, "0x70a08231" + addrw(LANE)), 16)
print("lane", LANE, "ETH", wei / 1e18, "USDC", usdc / 1e6)
assert wei >= 10**16, "lane underfunded for gas: %d wei" % wei
assert usdc >= FUND, "lane underfunded USDC: %d" % usdc

nonce = int(rpc("eth_getTransactionCount", [LANE, "latest"]), 16)
fh = rpc("eth_feeHistory", ["0x1", "latest", [50]])
base = int(fh["baseFeePerGas"][0], 16) or 10**5
MAXFEE = 3 * base + 10**6

def send(to, data, label):
    global nonce
    est = int(rpc("eth_estimateGas", [{"from": LANE, "to": to, "data": data}]), 16)
    txn = Account.sign_transaction({
        "to": to, "data": data, "value": 0, "nonce": nonce, "chainId": 4801,
        "gas": int(est * 1.5), "type": 2,
        "maxFeePerGas": MAXFEE, "maxPriorityFeePerGas": 10**6}, private_key=signer.key)
    h = rpc("eth_sendRawTransaction", ["0x" + txn.raw_transaction.hex()])
    rec = None
    for _ in range(60):
        rec = rpc("eth_getTransactionReceipt", [h])
        if rec:
            break
        time.sleep(3)
    assert rec, "no receipt for %s (%s)" % (label, h)
    assert rec["status"] == "0x1", "%s REVERTED in %s" % (label, h)
    nonce += 1
    print("STEP:", label, h, "gas", int(rec["gasUsed"], 16), "block", int(rec["blockNumber"], 16))
    time.sleep(2)
    return h, rec

receipts = {}
# leg1: verify ERC20 approve lane->permit2 (ENGINE92 says mined live); restore only if absent
alw = int(call(USDC, "0xdd62ed3e" + addrw(LANE) + addrw(PERMIT2)), 16)
leg1 = "live-verified (allowance=%d)" % alw
if alw < FUND:
    print("STEP: leg1 restore approve(lane->permit2, MAX160)")
    h1, _ = send(USDC, "0x095ea7b3" + addrw(PERMIT2) + padw(MAX160), "leg1_approve_permit2")
    receipts["leg1_approve_permit2"] = h1
    leg1 = "re-mined live"

# createBill oracle: live V3-factory calldata from prior loop-proof runs (call-shape oracle law)
print("STEP: resolve createBill oracle from live precedent txs")
txpool = []
for f in [os.path.join(SEC, "contract_loop_proof_state.json")] + glob.glob(os.path.join(SEC, "contract_loop_proof_run*.log")):
    if os.path.exists(f):
        txpool += re.findall(r"0x[0-9a-f]{64}", open(f, errors="ignore").read())
oracle = None
for h in dict.fromkeys(txpool):
    try:
        t = rpc("eth_getTransactionByHash", [h])
    except Exception:
        continue
    if t and t.get("to") and t["to"].lower() == FACTORY.lower() and len(t["input"]) > 10:
        oracle = t
        break
assert oracle, "no live V3-factory createBill precedent found in lane state/logs"
pre = call(FACTORY, oracle["input"], frm=LANE)
print("preflight createBill staticCall OK; selector", oracle["input"][:10])

# leg2: createBill
h2, rec2 = send(FACTORY, oracle["input"], "leg2_createBill")

# new bill address: 20-byte candidates from receipt logs, confirmed via factory.isBill()
cands = set()
for lg in rec2["logs"]:
    d = lg["data"][2:]
    for i in range(0, len(d) - 63, 64):
        w = d[i:i + 64]
        if w[:24] == "0" * 24:
            cands.add("0x" + w[24:])
    for tp in lg["topics"][1:]:
        if tp[2:26] == "0" * 24:
            cands.add("0x" + tp[26:])
isb = sel("isBill(address)")
bill = None
for c in cands:
    if c.lower() in (FACTORY.lower(), USDC.lower(), PERMIT2.lower(), LANE.lower()):
        continue
    try:
        r = call(FACTORY, isb + padw(int(c, 16)), frm=LANE)
        if r and int(r, 16) == 1:
            bill = c
            break
    except Exception:
        pass
    time.sleep(1)
assert bill, "bill extraction failed over %d candidates" % len(cands)
print("bill", bill)

# leg3a: permit2 internal approve (USDC, bill, MAX160, exp)
exp = int(time.time()) + 30 * 86400
d3 = sel("approve(address,address,uint160,uint48)") + addrw(USDC) + addrw(bill) + padw(MAX160) + padw(exp)  # P2SEL-FIX: canonical 0x87517c45; stale 0xec0c6c45 reverted live 4801
call(PERMIT2, d3, frm=LANE)  # preflight
h3, _ = send(PERMIT2, d3, "leg3a_permit2_approve")

# leg3b: callBill(bill, fundEscrowFromPermit2(FUND)) — exact ENGINE101 4-leg shape
inner_sel = sel("fundEscrowFromPermit2(uint256)")
assert inner_sel == "0x1e0d5429", "inner selector %s != ratified 0x1e0d5429" % inner_sel
d4 = ("0x7396c6bd" + padw(int(bill, 16))
      + "0000000000000000000000000000000000000000000000000000000000000040"
      + "0000000000000000000000000000000000000000000000000000000000000024"
      + inner_sel[2:] + padw(FUND) + "0" * 20)
call(FACTORY, d4, frm=LANE)  # preflight
h4, rec4 = send(FACTORY, d4, "leg3b_callBill_fund")

# readbacks (value-poll; stale replicas return wrong values silently)
def pollv(fn, pred, tries=20):
    for _ in range(tries):
        try:
            v = fn()
            if pred(v):
                return v
        except Exception:
            pass
        time.sleep(3)
    return None

esc = pollv(lambda: int(call(bill, sel("escrowBalance()")), 16), lambda v: v == FUND)
bl = pollv(lambda: int(call(USDC, "0x70a08231" + addrw(bill)), 16), lambda v: v == FUND)
pm_ok = None
try:
    r = call(PERMIT2, sel("internalApprovals(address,address,address)") + addrw(LANE) + addrw(USDC) + addrw(bill))
    pm_ok = int(r[2:66], 16) > 0
except Exception:
    pm_ok = "getter-absent (permit2 minimal)"
# EscrowFunded event topic0 from ENGINE101 pin
ef = any(lg["topics"][0] == "0x511c3b325f63024e6754176648b89f4bab878b1712366d9bf3729c501dcbad79" for lg in rec4["logs"])
eth_end = int(rpc("eth_getBalance", [LANE, "latest"]), 16)
usdc_end = int(call(USDC, "0x70a08231" + addrw(LANE)), 16)
assert esc == FUND and bl == FUND, "READBACK FAIL esc=%s usdc_at_bill=%s" % (esc, bl)

for lbl, h in [("leg2_createBill", h2), ("leg3a_permit2_approve", h3), ("leg3b_callBill_fund", h4)]:
    r = rpc("eth_getTransactionReceipt", [h])
    receipts[lbl] = {"tx": h, "status": r["status"], "block": int(r["blockNumber"], 16),
                     "gas_used": int(r["gasUsed"], 16), "logs": len(r["logs"])}

out = {
    "card": "t_f0f1255e",
    "engine": "SEPOLIA-E2E-LEG23 (re-arm of t_9ea0296a)",
    "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "recipe_source": "proofs/ENGINE101_FORK_REHEARSAL_20261129.json @ tanda-sync main e3158c33a",
    "chain": 4801, "rpc_pair": RPC, "lane": LANE,
    "custody": "testnet_signer.key derives lane (identity asserted at runtime; secret never printed; no key hunting)",
    "entrypoints": {"factory": FACTORY,
                    "impl": "0xd0CC3595679A36b64c860568217b623605980e6a",
                    "usdc": USDC, "permit2": PERMIT2},
    "funding_at_start": {"eth_wei": wei, "usdc_units": usdc},
    "leg1_status": leg1,
    "createbill_oracle_tx": oracle["hash"],
    "receipts": receipts, "bill": bill,
    "readbacks": {"escrowBalance": esc, "usdc_at_bill": bl,
                  "permit2_internal": pm_ok, "EscrowFunded_topic0_in_leg3b": ef,
                  "usdc_at_lane_end": usdc_end, "eth_end_wei": eth_end},
    "selectors": {"createBill": oracle["input"][:10], "callBill": "0x7396c6bd",
                  "fundEscrowFromPermit2": "0x1e0d5429", "permit2_approve": sel("approve(address,address,uint160,uint48)")},
    "zero_secret_note": "key material via ~/.hermes-secrets loader only; values never printed",
}
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root
p = "proofs/SEPOLIA_E2E_LEG23_t_f0f1255e_20261129.json"
open(p, "w", newline="\n").write(json.dumps(out, indent=2) + "\n")
data = open(p, "rb").read().replace(b"\r\n", b"\n")
print("PROOF_PATH", os.path.abspath(p))
print("BYTES", len(data))
print("SHA256_LF", hashlib.sha256(data).hexdigest())
print(json.dumps(out["receipts"], indent=1))
print("BILL", bill)
subprocess.run(["git", "add", p], check=True)
subprocess.run(["git", "commit", "-q", "-m",
                "proof(SEPOLIA-E2E-LEG23): live 4801 legs 2-4 on funded lane 0xA462 - createBill + permit2 approve + fundEscrowFromPermit2, readbacks green"], check=True)
push = subprocess.run(["git", "push", "origin", "main"], capture_output=True, text=True)
print("PUSH", push.returncode, (push.stderr or push.stdout)[-200:])
print("HEAD", subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
