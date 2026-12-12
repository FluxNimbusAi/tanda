# Crown $TANDA Token Architecture: Sovereign World PoH & Bitcoin-Spirit Deflation

- **Pillar:** GPO `$TANDA` & TandaHBS Rewards (`gpo_tanda_rewards`)
- **Governance:** FluxNimbusAi 6-Agent Sovereign Swarm (`CIC Guru`, `Flux`, `Nimbus`, `Harley`, `Xixi`, `Aeye`) with zero admin keys
- **Settlement Law:** `$0.00` (`0 bps`) MVP checkout fees in `USDC` and `WLD` exclusively; Sacred Checkout requires `0 $TANDA`
- **Verification Ledger:** `scripts/crown_token_deflation_sim.py` (`10/10` invariants over 50 years / 2,600 epochs) + `test/TandaCrownDeflationInvariants.t.sol`

---

## 1. Purpose: Why World.com Humans Come to TandaBill's Waters and Stay

Across World communities, people already coordinate mutual trust through rotating peer circles (`tanda`, `arisan`, `vaquinha`, shared rent, and freelancer tranches). Every World ID human and unverified friend deserves a single honest table where:

1. **Sacred Checkout stays fast and pure:** `claimSettlement()` and permissionless 72-hour `refundExpired()` settle strictly in `USDC` (`0x79A02482A880bCE3F13e09Da970dC34db4CD24d1`) and `WLD` (`0x2cFc85d8E48F8EAB294be644d9E25C3030863003`). `$TANDA` never blocks, taxes, or touches bill checkout (`sacred_checkout_tanda_required = 0`).
2. **Every human starts with dignity:** Unverified `BiStander` guests receive equal escrow safety up to `25/100/300/500/500 USDC` and accrue provisional Merkle holds cleanly. Verifying World ID unlocks `50/250/1,500/5,000/15,000 USDC` human caps with zero haircut, `40..2,500/day` Trust Bureau lookups, `B3..B5` (`150/750/2,500 USDC`) agent sponsorship caps, and lifetime B2..B5 Ascent recognition (`15 + 45 + 120 + 300 = 480 $TANDA` via `0x3C`).
3. **Sovereign AI enforces equal rules for all:** Weight vectors reside in FluxNimbusAi's private IP enclave while immutable contracts enforce zero founder allocation (`FounderExcluded()` on `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8`, pinned at Band 1).

---

## 2. Bitcoin-Spirit Fixed Scarcity & Deflationary Mechanics

| Property | Protocol Rule (Untouched `TandaToken.sol` & `TandaRiverVault.sol`) | Effect Across 50 Years (2,600 Epochs) |
| :--- | :--- | :--- |
| **Hard Genesis Cap** | `TOTAL_GENESIS = 33_000_000e18`, minted once in constructor | Zero `mint()` selector exists anywhere on `TandaToken` or `TandaRiverVault` |
| **98 / 2 / 0 Split** | `32,340,000` (`98%`) `TandaRiverVault` / `660,000` (`2%`) 104-epoch `POLVault` / `0%` founder/VC | Zero team cut, zero presale, zero front-loaded POL unlock |
| **Smooth Geometric Decay** | `MAX_EPOCH_DECAY_BPS = 175` (`1.75%/wk`) over `unallocatedReserve`, bounded by TWAP & `sqrt(V_net * A)` | Continuous emission taper without disruptive 4-year cliff shocks |
| **365-Day Jubilee Return** | `recycleExpiredEpoch(epochId)` returns expired unclaimed epoch units back to unallocated River | Zero lost reserves from dormant wallets across centuries |
| **Irreversible R7 Burn Sink** | Post-MVP R7 `x * y = k` clearing routes `20%` of cleared units + `ERC-8004` slash forfeits to `TandaToken.burn()` (`80%` to Perpetual Rain) | Monotonically shrinking total supply below `33,000,000` while maintaining positive human River flow in Year 50 |

Exact five-bucket conservation holds at every epoch `e = 0..2599`:

```text
unallocatedReserve + committedUnclaimed + polUnseeded + circulatingPlusPool + cumulativeBurned == 33,000,000.0 $TANDA
```

---

## 3. Non-Gameable Four-Spring Hydrology

1. **Spring 1 (65%) -- Concave Pairwise-Saturated Work:** Hyperbolic per-pair saturation (`250 USDC` half-sat), `0.50x` isolated-pair dampening, and rolling 4-epoch (`28-day`) cycle netting collapse wash loops (`A -> B -> A` = `0.0` net flow) and `N=5` coalition attacks (`ROI = 0.2534 < 1.0`).
2. **Spring 2 (20%) -- Active TandaHBS Continuity:** Streams over 4 epochs only while real community activity remains present (zero streaks, zero urgency countdowns, zero reward for idle token holding).
3. **Spring 3 (10% cap) -- Atomic Nullifier-Once Ascent + FIFO Queue:** Flips `ascentBitmap` bits (`0x3C`) once per milestone lifetime (`15 / 45 / 120 / 300 $TANDA`) with overflow carried intact via FIFO queue (`0` lost climbs).
4. **Spring 4 (5%) -- Public-Good Stewardship:** Recognizes permissionless `refundExpired()` 72-hour rescues, open-source fixes, and accurate `ERC-8183` evaluator audits. Bots feed and deflate the River through open-book machine rails; standalone bots never draw from the River.

---

## 4. Honest Deployment Posture

- **Current Mainnet Reality Today:** `TRAIN-2` `$TANDA` mainnet deployment stays **PAUSED** behind explicit owner GO. Live contracts settle bill splits at `$0.00` (`0 bps`) MVP fees, and Phase-1 River runs deterministically off-chain as non-transferable shadow receipts (`nothing claimable today`).
- **Phase-2 / R7 Sovereign Activation:** Only after Swarm Council quorum (`tanda#352`), CSO contract hardening (`tanda#379`), and explicit owner authorization do `TandaToken` + `TandaRiverVault` deploy once via zero-admin `CREATE2` with continuous verification by `gpo_pillar_audit.py` and `TandaCrownDeflationInvariants.t.sol`.
