# Crown $TANDA Token Architecture: Sovereign World PoH & Bitcoin-Spirit Deflation

- **Pillar:** GPO `$TANDA` & TandaHBS Rewards (`gpo_tanda_rewards`)
- **Governance:** FluxNimbusAi 6-Agent Sovereign Swarm (`CIC Guru`, `Flux`, `Nimbus`, `Harley`, `Xixi`, `Aeye`) with zero admin keys
- **Settlement Law:** `$0.00` (`0 bps`) MVP checkout fees in `USDC` and `WLD` exclusively; Sacred Checkout requires `0 $TANDA`
- **Verification Ledger:** [`scripts/tandanomics_v3_reconciliation_sim.py`](../scripts/tandanomics_v3_reconciliation_sim.py) (`12/12` invariants across 50 years / 2,600 epochs) + `scripts/crown_token_deflation_sim.py` (`10/10` invariants)

---

## 1. Purpose: Why World.com Humans Come to TandaBill's Waters and Stay

Across World communities, people already coordinate mutual trust through rotating peer circles (`tanda`, `arisan`, `vaquinha`, shared rent, and freelancer tranches). Every World ID human and unverified friend deserves a single honest table where:

1. **Sacred Checkout stays fast and pure:** `claimSettlement()` and permissionless 72-hour `refundExpired()` settle strictly in `USDC` (`0x79A02482A880bCE3F13e09Da970dC34db4CD24d1`) and `WLD` (`0x2cFc85d8E48F8EAB294be644d9E25C3030863003`). Consumer P2P escrow carries `$0.00` (`0 bps`) fee by contract construction (`sacred_checkout_tanda_required = 0`).
2. **Every human starts with dignity:** Unverified `BiStander` guests receive equal escrow safety up to `25/100/300/500/500 USDC`. Verifying World ID unlocks the UX `B1 -> B5` Trust Band ceiling ladder (`3 / 10 / 25 / 60` clean diverse splits across `2 / 4 / 8 / 15` distinct peers -> `50/250/1,500/5,000/15,000 USDC` human caps), `40..2,500/day` Trust Bureau lookups, `B3..B5` (`150/750/2,500 USDC`) HBA sponsorship caps, and exclusive Chain-480 pull-claim eligibility.
3. **Sovereign AI enforces equal rules for all:** Contracts exclude `FounderExcluded()` (`0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8`) and hardcoded Canary HBAs (retired Dec-14 orphans `0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A`, `0xf19E3F24040824D96fb95eb904d7c868f2E5db51` + WAVE_SOVEREIGN_15 Gate A v2 re-mint `0x3339c511143da4c1654d6a5210A1BBACFa10e1f3`, `0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1`) at `0 $TANDA`.

---

## 2. Bitcoin-Spirit Fixed Scarcity & TandaNomics v3.1 Solvency

| Property | Constitutional Rule (`TandaToken.sol` & v3.1 Off-Chain Math) | Effect Across 50 Years (2,600 Epochs) |
| :--- | :--- | :--- |
| **Hard Genesis Cap** | `TOTAL_GENESIS = 33_000_000e18`, zero `mint()` selector | Immutable ceiling; zero inflation above `33M` |
| **98 / 2 / 0 Split** | `32,340,000` (`98%`) `TandaRiverVault` / `660,000` (`2%`) 104-epoch `POLVault` / `0%` founder/VC | Zero team cut, zero presale, Canary HBAs `0 $TANDA` |
| **Utilization-Gated Halving** | `E_t = E_base * 2^(-t/tau) * (N_t / (N_t + 5000))`, `tau = 208` wks, `E_base = 107,591.69` | Eliminates early `N=5` whale capture (`57.9% -> 0.0%`); un-emitted `(1 - g(N))` stays locked in Vault |
| **Adaptive Commercial Burn** | `beta_{t+1}` bounded `[0.10, 1.50]` (`+/-0.05/wk`, floor `F_floor = 10,000`) over RCR commercial fees | Funded solely by ERC-8183 agent batches, B2B MCP/API packs, and protocol-reserve surplus (`$0` P2P consumer fee) |
| **2-Layer Chain-480 Pull-Claim** | `1:1` World ID Nullifier + live claim-time TandaHBS check | Gaming redirects `100%` to burn; expired inattention splits `50%` burn / `50%` FP Insurance Reserve (`5%/epoch` FIFO cap) |

Exact six-bucket conservation holds at every epoch `e = 0..2599`:

```text
unallocatedVault + pendingUnclaimed + fpInsuranceReserve + polUnseeded + circulatingPlusPol + cumulativeBurned == 33,000,000.0 $TANDA
```

---

## 3. Effort-Fair 3-Pool Artifact Shapley PoC (`40% / 35% / 25%`)

1. **Pool 1 (`40%`) — Kaizen Builder Pool:** Verified merged artifacts across approved classes only; unmerged automated noise earns `0`; reciprocal `A <-> B` merge-trading loops earn `0`; Shapley shares apply concave saturation.
2. **Pool 2 (`35%`) — Diverse Escrow Pool:** RCR-weighted net settlements across distinct peers (`zero streaks`, `zero urgency timers`), hardened by S2 connected-component funding-graph caps and T5-dust grouping.
3. **Pool 3 (`25%`) — TandaSave Stewardship Pool:** Sustained non-custodial Chain-480 Morpho reserve balance (`min(7d TWAB, 7d Median)` on `app.tandabill.world/save`, `0%` fee on principal, zero paid boosts); 1-minute flash deposits earn `0`.

*(Historical note: the Wave-111 UX B1..B5 cadence `3 / 10 / 25 / 60` settled bills remains strictly the consumer Trust Band ceiling ladder, never a PoC mining multiplier.)*

---

## 4. Honest Deployment Posture (`TRAIN-2` PAUSED)

- **Current Mainnet Reality Today:** **`TRAIN-2` Solidity token deployment is PAUSED (HARD NO-GO).** Live Chain-480 bill contracts settle at `$0.00` (`0 bps`) consumer fees, `app.tandabill.world/save` surfaces non-custodial Reserve & `$TANDA · TandaRiver` showcase telemetry, and Phase-1 TandaNomics v3.1 runs off-chain with `0` extractable payout today.
- **Future Activation Gate:** Requires Swarm parity verification and explicit Owner GO before deploying any immutable Vault/Token contracts (`gpo_pillar_audit.py` + Foundry invariants remain fail-closed).
