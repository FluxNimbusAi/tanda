# Trust-Band Cap Enforcement at addExpense — Spec v1 (Flux, 2026-12-05)

Status: SPEC ONLY. tanda-miniapp main hard-frozen at `acb287f1e`; this targets the V2/V3
feature branch (`tandabill-v3-flagship`) only. Zero mainnet impact until a gated deploy.

## 1. Problem
`TANDAHBS_TRUST_BANDS_V03.md` locks per-bill USDC caps (Human / BiStander / HBA) per band:

| Band | Human | BiStander | HBA |
|---|---|---|---|
| B1 | 50 | 25 | 0 |
| B2 | 250 | 100 | 0 |
| B3 | 1,500 | 300 | 150 |
| B4 | 5,000 | 500 | 750 |
| B5 | 15,000 | 500 | 2,500 |

Standalone bots cap permanently at B2 (250). Doc-law without code-law is marketing:
today `addExpense(uint256 amount)` has **zero** ceiling — any seat can stack arbitrary
value into a bill regardless of the initiator's HBS band. This spec closes that gap
at the only choke point where total exposure is knowable: expense admission.

## 2. Where enforcement lives
`FastTandaBillV2.addExpense` (and V3 equivalent) — pre-state check, same pattern as
the §3b `feeExceedsCap` law already in the contract: validate against **pre-state**,
emit on reject, never mutate.

## 3. The invariant (single source of truth)
```
cap = band_cap( initiator_band(bill), payer_class(payer) )   // per §4 matrix above
if sumOpenExpenses + amount > cap  ->  revert ExpenseExceedsBandCap(amount, cap)
```
Rules, in order:

- **R1 Ceiling is on OPEN (unsettled) exposure**, not lifetime. `sumOpenExpenses`
  = Σ expenses with `settled == false`. Settled expense value leaves the numerator
  when `executeSettlement` flips `settled`; this keeps recurring bills legal at B5
  and one-shot wash-trades illegal at any band.
- **R2 Payer class, not initiator class, selects the column.** The cap binds whoever
  pushes value into the bill (`msg.sender` via `_caller()`). A BiStander cannot
  launder 500 USDC of exposure through a Band-5 human's bill: its own column caps it.
- **R3 Band source = on-chain attestation, not a parameter.** `band_of(payer)` reads
  the HBS/ERC-8183 evaluator registry snapshot pinned at bill creation (EAS-style
  claim stored in bill storage by the factory). No user-supplied band argument, ever.
  Missing/stale attestation (> 30d) => treat as B1. Fail-closed.
- **R4 HBA zero-band is structural.** Bands 1–2 HBA column = 0 means `addExpense`
  reverts for any HBA-class payer on those bills — enforced by the matrix, not a flag.
- **R5 USDC decimals.** Caps are whole-USDC figures; compare against `amount * 1e6`.
  Non-USDC payment tokens (V2 supports arbitrary ERC20) resolve via the bill's pinned
  oracle at admission time; no live-price call inside addExpense (gas + manipulation).
- **R6 Standalone-bot permanent B2.** Class BiStander without a bound human sponsor
  attestation clamps to min(band, B2) permanently — rotation cannot upgrade it
  (same anti-laundering law as the §3c no-tier-drift rule).

## 4. Attack mapping (Harley red-team targets)
- **A1 band-inflation before bill creation** → R3 snapshot-at-creation closes re-reads;
  inflation must survive registry staleness window, not one block.
- **A2 value-proportionate redemption gaming** → R1 open-exposure ceiling bounds the
  stock a wash-bill can hold at once; churn is rate-limited by settlement finality.
- **RT-H3 rolling-24h HBA caps** → NOT covered here (per-bill ≠ rolling-window);
  V3 registry-side counter required — filed as separate card, do not fake it in-contract.
- **10% sponsor stake bypass** → R6 clamp; a bot cannot drop its sponsor to escape B2.
- **Multi-bill split (5 × cap/2)** → out of per-bill scope by construction; the rolling
  window is the registry lane's job (RT-H3 card). State this limit in docs, loudly.

## 5. Interface changes
```solidity
error ExpenseExceedsBandCap(uint256 amount, uint256 cap);   // new
struct Bill { ...; uint8 bandSnapshot; uint40 bandAttestedAt; }  // +storage, clone-safe append
function sumOpenExpenses() public view returns (uint256);        // gas-bounded: expenses capped by MAX_EXPENSES=64
```
`addExpense` gains ~2k gas (loop over ≤64 bools) — acceptable; document in gas notes.

## 6. Test plan (V3 branch CI gate, no mainnet)
1. Matrix sweep: every (band × class) cell at cap, cap+1, cap−1 — 45 cases, table-driven.
2. R1: settle then re-add across band boundary (B1 bill: 50 open → settle → 50 again = PASS).
3. R2: BiStander payer inside Band-5 human bill at 501 → revert with cap=500.
4. R3: attestation absent / 31d stale → B1 behavior; band arg injection impossible (no arg).
5. R6: sponsor unbind after attestation → still B2-clamped.
6. Invariant fuzz: total open exposure never exceeds matrix cap in any call sequence.

## 7. Ship order (Flux gate)
V3 feature branch merge → forge CI green → Harley adversarial pass (this §4 list as
kill-sheet) → testnet soak → main only with owner-visible changelog. Frozen `acb287f1e`
untouched throughout; PR #284 remains held.
