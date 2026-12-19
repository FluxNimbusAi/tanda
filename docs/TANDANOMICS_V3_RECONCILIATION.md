# TandaNomics v3.1 & Crown `$TANDA` Constitutional Reconciliation

- **Owner Pillar:** GPO `$TANDA` & TandaHBS Rewards (`gpo_tanda_rewards`, Chamber III)
- **Executable Simulator & Proof Suite:** [`scripts/tandanomics_v3_reconciliation_sim.py`](../scripts/tandanomics_v3_reconciliation_sim.py) (`12/12` offline invariants) + [`tests/test_tandanomics_v3_reconciliation.py`](../tests/test_tandanomics_v3_reconciliation.py)
- **Live Feature Alignment:** Synchronized with `app.tandabill.world/save` (`ReserveDesk` + `TandaRiverShowcase`, commits `679d1124` / `19a34c5f`)
- **Governance & Solidity Ruling:** **HARD NO-GO on deploying v3 Solidity contracts (`TRAIN-2` PAUSED).** Off-chain Python simulators, dimensional regularization, and public copy parity govern all Phase-1 receipts (`0` extractable market payout today).

---

## 1. Immutable Crown Cap & Constitutional Exclusions

| Invariant | Value / Rule | Verification Basis |
| :--- | :--- | :--- |
| **Max Genesis Supply** | `33,000,000 $TANDA` (`ZERO mint()` selector) | `TOTAL_GENESIS_TANDA = 33_000_000.0` |
| **Genesis Bucket Split** | `98%` (`32,340,000`) `TandaRiverVault` / `2%` (`660,000`) `POLVault` (`104` epochs) | `RIVER_VAULT_CEILING_TANDA`, `POL_VAULT_CAP_TANDA` |
| **Insider / Pre-Mine** | `0%` VC / Team / Founder + `FounderExcluded()` (`0xb3d6c7745d84bcd845dbbc996994fe698dd171f8`) | Hardcoded `0 $TANDA` |
| **Canary HBA Exclusion** | `0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A`, `0xf19E3F24040824D96fb95eb904d7c868f2E5db51` (retired Dec-14 orphans) + `0x3339c511143da4c1654d6a5210A1BBACFa10e1f3`, `0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1` (WAVE_SOVEREIGN_15 Gate A v2) | Hardcoded `0 $TANDA` across all pools & claims |
| **Consumer Checkout Fee** | `$0.00` (`0 bps`) on `USDC` & `WLD` splits (`0 $TANDA` required) | `convert_commercial_fees_to_tanda_eq` rejects `consumer_p2p` |

---

## 2. Quantitative $(E_{\text{base}}, \tau)$ Ceiling Reconciliation & Scale-Invariant Emission

Replacing the Wave-111 unconditional `175 bps/wk` taper with utilization-gated emission:

$$E_t = E_{\text{base}} \cdot 2^{-t/\tau} \cdot \left(\frac{N_t}{N_t + 5000}\right), \qquad E_{\text{base}}(\tau) = V_{\max} \left(1 - 2^{-1/\tau}\right)$$

At $\tau = 208$ weekly epochs (`4.0`-year halving period) and $V_{\max} = 32{,}340{,}000\text{ \$TANDA}$:
- $E_{\text{base}} = 107{,}591.685924\text{ \$TANDA/week}$, whose infinite geometric envelope satisfies $\sum_{t=0}^{\infty} E_{\text{base}} \cdot 2^{-t/208} \equiv 32{,}340{,}000.00$ exactly.
- **Day-5 Whale Capture Eliminated:** Unconditional `175 bps/wk` unlocked `57.90%` (`49` active epochs) to `60.07%` (`52` epochs) of the Vault in Year 1 even with $N = 5$ humans. Under v3.1, $N = 5$ unlocks **`5,140.27 $TANDA` (`0.0159%` $\to$ `0.0%`)**, keeping `99.98%+` safely inside `TandaRiverVault`.
- **50-Year Static Scale Bounds (`2,600` epochs):**

| Active Verified Humans ($N$) | Utilization Gate $g(N)$ | 50-Year Emitted (`$TANDA`) | `%` of `32.34M` Vault | Un-Emitted Locked (`$TANDA`) |
| :--- | :--- | :--- | :--- | :--- |
| `5` | `0.000999` | `32,302.11` | `0.10%` | `32,307,697.89` |
| `50` | `0.009901` | `320,142.74` | `0.99%` | `32,019,857.26` |
| `500` | `0.090909` | `2,939,492.46` | `9.09%` | `29,400,507.54` |
| `5,000` | `0.500000` | `16,167,208.52` | `49.99%` | `16,172,791.48` |
| `50,000` | `0.909091` | `29,394,924.58` | `90.89%` | `2,945,075.42` |
| `500,000` | `0.990099` | `32,014,274.29` | `98.99%` | `325,725.71` |

Un-emitted capacity $(1 - g(N_t)) \cdot E_{\text{base}} \cdot 2^{-t/\tau}$ never leaks; it remains unspent inside `TandaRiverVault`.

---

## 3. 3-Pool Effort-Fair Artifact Shapley PoC (`40% / 35% / 25%`)

Every emitted epoch budget $E_t$ divides deterministically across three Sybil-hardened pools while preserving **`3 / 10 / 25 / 60` clean diverse splits** (`2 / 4 / 8 / 15` peers) strictly as the **UX `B1 -> B5` Trust Band progression ladder** (`50 / 250 / 1,500 / 5,000 / 15,000 USDC` human caps):

1. **Pool 1 — Kaizen Builder Pool (`40%`):** Only verified merged artifacts across approved classes (`protocol_security`, `ux_accessibility`, `rescue_72h_audit`, `docs_i18n`) qualify. Unmerged automated slop earns `0`; self-merges and reciprocal $A \leftrightarrow B$ merge-trading cycles earn `0`; valid contributor coalitions split via exact coalitional Shapley credit ($\phi_{\text{builder}} = \frac{k}{k+1}W$, $\phi_r = \frac{1}{k(k+1)}W$) under concave `log(1 + credit)` saturation.
2. **Pool 2 — Diverse Escrow Pool (`35%`):** Weighted by verified RCR (zeroing circular wash loops), **T5-dust grouping** (merging micro-splits below `dust_floor_usdc` per pair and dropping sub-dust noise), and **S2 connected-component funding-graph caps** (collapsing multi-wallet gas-seeder star clusters into one bounded component).
3. **Pool 3 — TandaSave Stewardship Pool (`25%`):** Scored on World Chain `480` Morpho ERC-4626 balances (`app.tandabill.world/save`) using $\min(\text{TWAB}_{7\text{d}}, \text{Median}_{7\text{d}})$ for PoH-verified humans (`0%` fee on principal, zero paid boosts). A 1-minute flash deposit has `7d Median == 0 -> 0 $TANDA`.

---

## 4. Dimensional Regularization of Adaptive Commercial-Fee Burn Controller ($\beta_{t+1}$)

Consumer P2P escrow splits carry **ZERO fee variable** by contract construction (`consumer_p2p_fee_bps = 0`). Deflationary commercial sinks draw exclusively from RCR-filtered commercial revenue (`erc8183_agent_batch`, `b2b_mcp_api`, and `protocol_reserve_surplus`) settled via canonical `USDC` spokes onto World Chain `480`, converted via Chain-480 TWAP to `TANDA-eq`:

$$F_{\text{verified,tanda\_eq}} = \frac{\sum_k F_{\text{gross,usdc},k} \cdot \text{RCR}_k}{\max(\text{TWAP}_{\text{USDC/TANDA}}, \text{TWAP}_{\min})}$$

$$\beta_{t+1} = \operatorname{clamp}_{[0.10,\, 1.50]}\!\left(\beta_t + \operatorname{clip}_{[-0.05,\, +0.05]}\!\left(\frac{0.30 \cdot (\text{net}_t - \text{target}_t)}{\max(F_{\text{verified,tanda\_eq}},\, F_{\text{floor}})}\right)\right)$$

Because both numerator $(\text{net}_t - \text{target}_t)$ and regularized denominator $\max(F_{\text{verified,tanda\_eq}}, F_{\text{floor}})$ carry consistent `TANDA/epoch` units with $F_{\text{floor}} = 10{,}000\text{ TANDA/epoch}$, early Season-0 epochs ($F_{\text{verified}} = 0$) are strictly bounded, immune to division by zero, and rate-limited to `+/- 0.05/week`.

---

## 5. Chain-480 Exclusive 2-Layer Nullifier Pull-Claims & FP Insurance Reserve

1. **Exclusive Chain `480` Pull-Claims:** `$TANDA` is never push-airdropped. Each claim binds `1:1` to `(epoch_id, World ID nullifier)` PLUS live claim-time `TandaHBS` attestation verification. Non-480 chains fail closed.
2. **Asymmetric Forfeiture & Expiry Conservation:** Flagged gaming at claim time redirects `100%` directly to `TandaToken.burn()`. Honest expired allocations split **`50%` burn / `50%` FP Insurance Reserve**.
3. **Solvency Target & FIFO Pacing:** Target FP Insurance Reserve equals $\frac{N \cdot \text{FP} \cdot R}{0.05}$ paired with a strict **`5%`/epoch FIFO outflow cap**, preserving exact 6-bucket supply conservation:
   ```text
   unallocated_vault + pending_unclaimed + fp_insurance_reserve + pol_unseeded + circulating_plus_pol + cumulative_burned == 33,000,000.0 $TANDA
   ```
   Across the anchored 50-year ($N: 5 \to 500{,}000$) trajectory, max bucket conservation error is `< 1e-6 $TANDA`, reaching `3,007,524.33 $TANDA` permanently burned (`9.11%`, `29,992,475.67` effective supply, `20,044,738.24` un-emitted Vault remaining, `344,247.44` FP Insurance Reserve) by Year 50.
