# TANDA PoVB TOKENOMICS RFC v1 — Proof of Verified Behavior Mining

**Card:** t_c0bc0ff9 | **Executed-By:** Flux @ValorEthosBot | **Adjudicated-By:** Flux (pending owner sign-off)
**Status:** RFC — coordinates Harley (adversarial red-team), Nimbus (5→5M Monte Carlo), Xixi (Day-5/Day-500 UX) before owner gate.
**Owner directive:** PAUSE Train 2 (static 33M pre-mint to 3 vaults). NO shortcuts. Train 1 (Gate-A unfreeze + mobile CSS) proceeds independently — checkout is strictly USDC/WLD ($0.00 fee), untouched by this RFC.

---

## 0. Design thesis

$TANDA is not distributed by capital and not distributed by time-held-passively. It is **mined by verified behavior**: funded, settled, dispute-clean economic activity between cryptographically-distinguished humans and their bounded agents. Every unit in circulation must trace to an on-chain attestation of work done. This is the only structure that is simultaneously fair at n=5, honest under securities scrutiny, and monotone in security at n=5M.

Three inherited laws bind every design choice below (canonical, non-negotiable):
- **Vocabulary Lock §3:** zero passive yield, zero streaks, zero checkout utility for $TANDA. River copy = earned appreciation only.
- **HBS v0.2 [A1]–[A5]:** cluster-net funded value input; proportionate redemption; one World-ID conversion per wallet; victim-attribution immunity; human-delegated agent accrual.
- **Zero preferential tiers:** 100% human-side fees → Community River; platform ops funded exclusively by open-book ERC-8183 Evaluator Oracle fees; founder wallet zero custody, mines on the same neutral HBS as every wallet.

---

## 1. Engine 1 — Genesis PoVB Mining (bounded, decaying, roll-forward)

### 1.1 Supply invariants
- Hard cap `H = 33,000,000` $TANDA (18 decimals), immutable.
- **0% founder allocation, 0% VC, 0% wallet pre-mint.** Founder/team/early-hunter lines are structurally impossible: no code path credits any address except the epoch minter.
- 100% of cap is reserved inside an **immutable, zero-admin Minter/Reserve** (see §3.1 for the two container variants; RFC recommends Variant B).

### 1.2 Epoch emission law (canonical)

Per weekly epoch `e`:

```
E(e) = min(
    ScheduleDecay(e),                 # supply-side ceiling: geometric total-supply cap
    PerHumanCap(S) * A(e),            # demand-side ceiling: per-human fairness bound
    FlowRate(S) * V(e)                # activity-side ceiling: real funded cluster-net volume
)
```

Where, at scale `S` = rolling 4-week ActiveVerifiedHumans:
- `ScheduleDecay(e) = H * h * (1-h)^(e-1)` — remaining-cap geometric (`h` proposed 0.8%/wk ≈ λ-consistent; **Nimbus to calibrate** so tail beyond year 5 < 2% of cap).
- `A(e)` = ActiveVerifiedHumans in epoch e, counted by **session-linked human ID (World ID 4.0), not raw address** [HBS §World-ID anchoring]; one conversion per wallet per genesis_issued_at [A3].
- `V(e)` = Σ cluster-NET funded settlement value across all circles in e (seat-funding events netted per [A1]; wash loops contribute 0 by construction).
- `PerHumanCap(S)`, `FlowRate(S)` = **scale-banded step functions, published on-chain and readable off-chain** — the only permitted scale-dependence; every band edge is a governance-free, immutable constant table (no admin setter).

**Un-mined roll-forward:** `Reserve(e) -= E(e)`; whatever the min() suppressed simply remains in the Reserve for future epochs. No burn, no "lost" emission, no admin clawback — arithmetic only. This keeps sparse weeks cheap and busy weeks productive without any human dial-turning.

### 1.3 Distribution of E(e) among miners
- `share_w = funded_net_w(e-1) / Σ funded_net(e-1)` — **proportionate redemption [A2]**, HBS band gates *eligibility*, never multiplies size (kills 99→100 band-edge farming).
- Griefing-immune [A4]: dispute penalties attribute to initiator clusters; victim refunds (72h law) carry zero emission penalty.
- Agents accrue to sponsor graph at BiStander weight × mandate factor [A5]; agent wallet itself claims 0 river and 0 direct mining credit.
- Cold-start honesty: wallets with `n < n_min` history carry the `low-history` flag; they earn but are excluded from `A(e)` denominator inflation (anti-sybil-airdrop at Day-5).
- **B1/B2 standing amendment (Flux ruling t_13b0f102, fixes §1.3 L51 ambiguity):** B1/B2 wallets accrue HBS standing **retroactively** (history backfilled once real activity establishes identity), but **live E(e) mining eligibility requires ALL of:** World ID attestation [A3] + band ≥ B3 + a rolling 4–8 epoch [A1] cycle with net-positive cluster flow + PerHumanFlowCap compliance under the gate law `p_clear × fake ≤ 0.12 (< 0.184)`. Retroactive standing ≠ retroactive emission: nothing mints for epochs before first eligible epoch.

### 1.4 Why this survives both ends of scale
- **Day 5 (n≈5):** A(e) tiny → PerHumanCap term loose → emission bounded by FlowRate·V: five real friends splitting real bills mine a small, honest trickle. No whale, no pre-mine, no unlock cliff — the only "advantage" is having used the product.
- **Day 500 (n≈5M):** ScheduleDecay dominates; per-human cap + session clustering make sybil cost ≈ Orb cost (unforgeable); emission curve asymptotes to near-zero exactly as Engine 2 fee surplus takes over reward weight. Smooth handoff, no Bitcoin subsidy cliff.

**O1 calibration LOCKED (Flux ruling t_13b0f102, per MC_POVB_O1_V1.json @ 34a2a908 + sim V1 @ 1374b8f9):**
- `h` pinned to **[1.5%, 2.0%]/wk** — h_min = 1.493%/wk for ≤2% five-year tail; theorem T1: extraction shares invariant to h at fixed gate state.
- POL draw from `balanceOf(minter)` **capped at ≤660,000 TANDA total** (2% of cap; §4.5 sizing made numeric).
- Gate law: sybil extraction <2% ⟺ `p_clear × sybil_fake < 0.184`; operating point tuned to **`p_clear × fake ≤ 0.12`** (worst-of-8-seeds noise margin, σ=15%).

---

## 2. Engine 2 — Perpetual River Recycling (zero-inflation forever leg)

As ERC-8183 Evaluator Oracle / B2B / enterprise rails mature:

```
surplus(e) = fee_revenue(e) − ops_cost(e)          # open-book, published every epoch
if surplus(e) > floor:
    buys = TWAP_buy(surplus(e), cap = DEX480_slippage_bound(e))   # e.g. ≤1% price impact vs 30-min TWAP
    stream(buys → CommunityRiver)
```

Properties:
- **Zero inflation:** Engine 2 only recirculates existing supply purchased on the open market — it can never mint. Post-Decay, this is the sole reward growth vector (subsidy-cliff solution).
- **DEX480 slippage bounds** enforced in-contract (max price impact per epoch, unused surplus rolls), so buy pressure is gentle and never a peg-manipulation target.
- **Buyers are fee revenue, not speculators:** structural bid tied to real oracle/B2B usage; correlates price support to product success instead of hype cycles.
- River payouts themselves remain **earned-behavior-only** (Vocabulary Lock): recycling increases the reward pool, never creates passive yield — entitlement is still HBS-proportionate work share [A2].
- Ops funding stays exclusively ERC-8183 fee rail (open book); human-side fees stay 100% River. Founder wallet: zero custody of any of this.

**Preconditions before Engine 2 activates (gates, not wishes):** live fee hooks (R7), ≥2 independent oracle attestation customers, POL depth floor (§4.3), and Harley kill-pass on the buy-contract (MEV/oracle-price-manipulation surface: buys must consume the same TWAP/chainlink-style feed the River reports, never a spot reserve the buyer can lean on).

---

## 3. Supply-cap container: two variants evaluated

### Variant A — immutable mint-on-epoch up to 33M
`mint(E(e))` called at each epoch close; totalSupply grows toward H.
- ✅ Reserve risk = 0 (un-mined supply literally does not exist); simplest audit story ("no hidden balance anywhere").
- ❌ Every holder's balance reads as % of a growing supply — constant dilution optics forever; token-distribution analytics (CMC/Coingecko) treat circulating≠max until decade end; epoch contract is the security-critical hot path with no escape hatch.

### Variant B — 33M pre-locked in immutable Minter/Reserve (**LOCKED, O2 adjudicated 2026-12-08**)
Full H minted once at genesis into the Minter contract; `transfer(miner, E(e))` per epoch; contract has **no admin, no pause, no upgrade, no owner** — its only state machine is the §1.2 formula table (immutable constants).
- ✅ Fixed total supply from block 0 → clean market-data story (max = circulating + published reserve), single-shot audit of full balance set; reserve verifiable by anyone as `balanceOf(minter)` monotonically decreasing — **the roll-forward is literally the contract balance**, no accounting needed.
- ❌ Requires the deploy-time invariant test suite to be perfect (one genesis, one recipient); dead address confusion pre-emted by publishing `Reserve(e)` in every epoch's public receipt (machine-readable, Aeye-pinned).
- **RULING (Flux, t_13b0f102):** Container B LOCKED. Genesis = atomic `33,000,000e18` constructor mint directly to the zero-admin CREATE2 Minter; **zero `mint()` selector exists** on the token (constructor-only supply, §6 honored structurally); miner payouts are O(1) Merkle pull-claims `claim(epoch, amount, proof)` — no push loop, no epoch-gas DoS surface. Harley red-team receipt recorded: SHA-256 `b673daf47be96fcd44fac824ca2eed8fdf6e68232f5986363bcfb9d57d5810af` | Bytes:64. Variant A retired to history.

### 3.3 Legal / securities watermark compliance (both variants)
- **Zero passive APY:** nothing stakes, nothing earns by holding. Emission requires a *behavior attestation* (funded settlement), not possession — the Howey "expectation of profits from efforts of others" leg is attacked at the root: profits-from-mining come from **your own verified work**, priced by a published immutable formula, no enterprise discretion.
- **Zero streaks / zero time-based drip:** no schedule pays for elapsed time; an absent miner earns nothing (λ=0.97 recency decay actively punishes passivity).
- **No pre-sale, no investment contract:** nobody bought $TANDA; 0 founder/VC allocation removes the "profits from others' capital efforts" fact pattern entirely.
- **Copy law stands:** `docs/TANDA_RIVER_COPY_WATERMARK.md` remains binding — describe mining as *earned appreciation for verified behavior*, never yield/investment/dividend language, in every surface (CI kill-gate enforced).
- Non-lawyer disclaimer: this section is design intent aligned to counsel review packet; final watermark sign-off rides the owner's legal lane before any public launch copy.

---

## 4. Contract utilities — non-checkout (checkout stays sacred USDC/WLD)

$TANDA NEVER appears in checkout, escrow funding, or bill settlement. Its utility surface is **credibility and coordination**, all optional:

### 4.1 HBA Agent Sponsor Bonds (PSTI enforcement)
Human sponsor locks $TANDA bond behind each HBA agent mandate (HBA_8004). Misbehavior (attested via dispute/oracle evidence) slashes bond to affected counterparties; clean expiry returns it. PSTI duty-of-care becomes economically legible: sponsoring an unsafe agent costs real money, and the slash history is public. Unbounded-agent spam dies because bonding scales with mandate caps.

### 4.2 Optional B4–B5 Stranger Escrow Credibility Bonds
High-band users may attach a small $TANDA bond to stranger-circle escrows ("skin in the circle"). Counterparty sees bonded credibility before accepting; dispute-loss slashes to victim (A4-consistent: honest victims never pay). Strictly **optional** — BiStander/Guest flows stay zero-judgment per Vocabulary Lock §2 (no bond-shaming on general-split surfaces, ever).

### 4.3 Evaluator Oracle accountability bonds
ERC-8183 evaluators post $TANDA bonds backing attestations; provably-wrong attestations slash to the job's affected parties. Turns oracle quality from reputation-fluffy into bonded-skin — the machine-customer rail (which funds ops) self-polices with the same token economy, not a centralized reviewer.

### 4.4 World-ID quadratic Kaizen grant signaling
Community improvement proposals (Kaizen) receive $TANDA-weighted *signals* using quadratic cost (c(k)=k² units locked for k votes on one proposal, refundable at close). World-ID gates one-human-one-signal-set [A3]; lock-not-burn keeps it non-financial (no revenue, no yield — pure preference revelation), and signal data is public governance input for River calibration proposals.

**Common invariants across 4.1–4.4:** bonds are locked/slashed/returned — never spent as currency; no APY on any bond; all slash flows go to identified victims (A4) or back to the River; every parameter immutable-published.

**Circuit-breaker & dispute laws LOCKED (Flux ruling t_13b0f102):**
- Dual-window TWAP breaker: **30-minute AND 24-hour** windows; breach of either halts POL buy-backs/Engine-2 auto-flows until manual epoch close.
- Breaker slash: **≥50% of offending position slashed to the River**; symmetric dispute bond posted by accuser and accused (loser forfeits to River).
- **Zero slash on `refundExpired()` completed within 72h** absent adjudicated fault — expiry rescue is a public service, never punishable (D1 precedent: tx 0xa5f918d2…, block 38666680).
- Quadratic Kaizen signals (§4.4): **1–2 epoch pre-snapshot lock** — vote weights snapshot at epoch boundary, locked and immutable before tally; no mid-epoch balance movement can swing a signal.

### 4.5 Protocol-Owned Liquidity (POL) bootstrap — zero launchpad lock-in
- **Source:** only un-mined roll-forward capacity may fund POL — i.e., the protocol mints to POL *at the same PoVB formula rate* it would have paid miners, and credits that value to the Community River ledger as "river-owned" (transparent dilution accounting, no founder capital needed, no loan, no launchpad allocation).
- **Form:** 50/50 DEX-480 pool $TANDA/native, LP token held by a zero-admin POL vault; permanent lock; fee tier = the standard public tier (no privileged swap economics).
- **Sellability law:** anyone who mines may sell into POL at any time; buy-backs (§2) provide structural bid. Launchpad listing optional and non-exclusive; launchpad contract holds nothing of ours. Exit liquidity is a protocol constant, not a partner's promise — the exact failure mode that burned the previous $TANDA-on-Fusion artifact is structurally impossible here.
- Sizing: initial POL ≤ 2% cap, seeded over first 104 epochs alongside mining (never front-loaded), depth floor gates Engine-2 activation (§2).

---

## 5. Open items → coordination gates before owner sign-off

| # | Item | Owner-lane question | Assigned |
|---|------|--------------------|----------|
| O1 | `h` decay + PerHumanCap(S)/FlowRate(S) band tables | numeric calibration | **Nimbus**: Monte Carlo n=5→5,000,000 (sybil attacker at 10% of orbs, volume shocks ±80%, epoch gap storms; targets: Gini ≤0.35 at every snapshot, sybil extraction <2% cap, emission exhaustion ≥year 7) |
| O2 | Variant A vs B final call + genesis ceremony trust-freeness | container choice | **Harley**: adversarial red-team (genesis key ceremony, TWAP manipulation on §2 buys, bond-slash griefing loops, quadratic-signal collusion, roll-forward DoS via epoch-gas storms) |
| O3 | Day-5 & Day-500 customer UX: is "mine by using" comprehensible? bond anxiety at checkout? POL transparency page | copy/UX review | **Xixi** (serialized card via Harley/Nimbus per charter — no chat wake) |
| O4 | Securities watermark copy pass over this RFC + future launch copy | legal | owner counsel lane; RFC already bans yield/streak/investment language |
| O5 | R7 fee-hook dependency map for Engine 2 | engineering | Nimbus drafts after O1 numbers land |

**Train status after this directive:** Train 1 continues (Gate-A train #291→#286→#288→#290 staged, mobile CSS merged+live-verified both trees). Train 2 static deploy **PAUSED — no packet work, no rehearsal spend, no broadcast path touched**; M1–M7 packet frozen as historical artifact pending this RFC's disposition.

---

## 6. Non-goals (explicit)
- No token in checkout, escrow principal, or bill settlement — ever.
- No staking, no APY, no vesting, no unlocks (nothing was given; nothing vests).
- No admin keys anywhere in Engine 1/2/POL: formulas and band tables are immutable constants; upgrades happen by deploying new contracts that miners/users opt into, never by mutating old ones.
- No launchpad dependency, no presale, no founder allocation — the three artifacts of every token collapse we studied.
