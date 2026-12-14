# TandaBill by FluxNimbusAi: Scientific Foundations, Behavioral Economics & Web3 Architecture

- **Owner Pillar:** GPO `$TANDA` & TandaHBS Rewards (`gpo_tanda_rewards`, Chamber III)
- **Canonical Verification Engine:** [`scripts/scientific_split_engine.py`](../scripts/scientific_split_engine.py) (`10/10` offline invariant self-test) + [`tests/test_scientific_split_engine.py`](../tests/test_scientific_split_engine.py)
- **Constitution Alignment:** Enforces `$0.00` (`0 bps`) Sacred Checkout (`USDC` / `WLD` exclusively, `0 $TANDA` required), `1:1` non-custodial escrow solvency, fixed `33,000,000` Crown `$TANDA` (`98%` River Vault / `2%` 104-epoch `POLVault` / `0%` `FounderExcluded()`), `zero streaks`, and full `gpo_pillar_audit.py` watermark compliance.

---

## 1. Scientific HCI & Behavioral Economics Laws

1. **Sweller Cognitive Load Theory (`4 +/- 1` Chunks) & 3-Layer Progressive Disclosure**
   - **Novice Default Layer:** Primary split views surface only `Who`, `How Much`, and `What For`, with `Equal Split` pre-selected and `<= 4` visual clusters per viewport.
   - **Contextual Expansion Layer:** Itemized OCR receipts, proportional tax/tip allocation, percentages, and shares expand in place inside native accessible `<details>` disclosures only on user intent.
   - **Power / Protocol Layer:** 5-band TandaHBS projections, Counterfactual What-Ifs, and 50-year Crown `$TANDA` conservation proofs remain tucked cleanly inside collapsible drawers.

2. **Psychophysical Ergonomics & Perception Laws**
   - **Hick-Hyman Decision Latency ($T = b \cdot \log_2(n + 1)$):** Restricts primary action views to one dominant CTA and at most `3` distinct navigation pathways.
   - **Fitts's Law ($MT = a + b \cdot \log_2(2D / W)$):** Primary transactional triggers (`Split Now`, `Settle Up`, `Submit`) require `>= 48px` (`min-block-size: 48px`) touch height in natural thumb-reach zones; secondary pills, tabs, and footer links enforce `>= 44px`, and micro-labels enforce `>= 12px` typography.
   - **Doherty Threshold (`< 400 ms`):** Decouples sub-`100 ms` optimistic UI + haptic acknowledgement from background Bundler / L2 settlement finality with idempotency keys and deterministic rollback.

3. **Kahneman-Tversky Loss-Aversion Framing & Calibrated Positive Friction**
   - **Neutral Harmony Framing ($\lambda \approx 2.25$):** Mediates peer reminders around restoring shared equilibrium (`"Settle 24.00 USDC to close Taco Tuesday cleanly"`) rather than debt-shaming (`OVERDUE DEBT`).
   - **Calibrated Positive Friction:** Splits `< 100.00 USDC` execute in a single Passkey / World App biometric confirmation; macro splits or recurring commitments (`>= 100.00 USDC`) require a tactile `1.2s` Hold-to-Confirm summary stating exact destination `USDC`/`WLD`, `$0.00` fee, and `0 $TANDA` requirement.
   - **Dignified Cold Start & Privacy Defaults:** Accounts start in `B1` with `$0` paywall and accountless `< 15s` link/QR checkout for unverified `BiStander` guests, upgrading with zero haircut upon World ID PoH verification. Participant financial amounts stay private by default.

---

## 2. Constitutional Reconciliation Matrix (Escrow Lockbox vs. Crown `$TANDA` River)

| Architectural Concern | General FinTech Concept | Canonical TandaBill Constitutional Standard |
| :--- | :--- | :--- |
| **Escrow Principal Storage** | Multi-party escrow accounting | `1:1` non-custodial `USDC` / `WLD` lockbox (`FastTandaBillV2.sol`): `ContractAssetBalance >= sum(ClaimablePrincipal)` with zero external lending or third-party rehypothecation. |
| **Positive-Sum Incentives** | Recurring rebates & habit loops | Separate fixed `33,000,000` Crown `$TANDA` **4-Spring Community River** (`65%` Concave Work / `20%` Multi-Epoch Continuity with zero urgency countdowns and `zero streaks` / `10%` Nullifier-Once `B2..B5` Ascent `480 $TANDA` / `5%` Stewardship). |
| **Default & Verification Discipline** | Stake slashing on participants | **Zero human bans (`Comeback Arc > Past`)** and `$0.00` (`0 bps`) MVP settlement fees (`claimSettlement()` + 72h `refundExpired()`). Slashing applies strictly to `ERC-8004` machine evaluator bonds in R7 flowing to `TandaToken.burn()`. |
| **Standing Progression Cadence** | Progressive standing unlock | Canonical `3 / 10 / 25 / 60` settled bills and `2 / 4 / 8 / 15` distinct peers (`B1..B5` human caps `50 / 250 / 1,500 / 5,000 / 15,000 USDC`; bureau quotas `15 / 40 / 120 / 400 / 1,000 / 2,500`). |

---

## 3. Deterministic Multi-Party Financial Math (`scripts/scientific_split_engine.py`)

1. **Integer-Only Monetary Rule:** IEEE-754 floating-point values are rejected at parse boundaries (`TypeError`). All balances compute strictly in integer atomic units (`10^6` micro-USDC, `10^18` WLD / `$TANDA`).
2. **Round-Robin Remainder Determinism:** Given remainder steps $r \in [0, n - 1]$, extra `$0.01` steps rotate across a canonical SHA-256 permutation `(circle_id, participants)` shifted by `split_index % n`, ensuring multi-dinner symmetry (`$100.00 / 3` across 3 rounds equals exact `$100.00` paid per person) and exact sum conservation.
3. **Proportional Itemized Receipt Allocation:** Tax and tip distribute in exact integer proportion to each participant's claimed item subtotal:
   $$\text{Total}_i = \text{Items}_i + (\text{Tax} + \text{Tip}) \times \left(\frac{\text{Items}_i}{\sum_{j=1}^n \text{Items}_j}\right)$$
4. **Min-Cash-Flow Debt Graph Simplification:** Directed bilateral IOUs across $N$ members reduce to $\le N - 1$ net settlement transfers with immutable `bill_id` SHA-256 lineage; circular `A -> B -> C -> A` wash loops collapse to `0` net transfers.

---

## 4. Mandatory 4-Step Pre-Commit Reflection Loop

Every PR modifying TandaBill consumer surfaces, split math, or tokenomics MUST pass:
1. **Novice vs. Power Test:** First-time user completes the primary flow in one glance (`<= 4` clusters, Equal default); custom math sits cleanly behind contextual disclosures.
2. **Invisible-Chain & Copy Watermark Scan:** Zero leaked `Gas`/`Gwei`/`Nonce`/`Seed Phrase`/`RPC`/`Revert`/`0x...` hexes, zero debt shaming, zero watermark or streak violations (`lint_human_financial_copy` + `gpo_pillar_audit.py`).
3. **Edge-Case Determinism Check:** Odd-cent remainders, proportional tax/tip, `A->B->C->A = 0` graph collapse, and `< 100` vs `>= 100 USDC` positive friction switch pass cleanly.
4. **Solvency & Cross-Repo Audit Verification:** `scientific_split_engine.py --self-test`, `crown_token_deflation_sim.py --self-test`, `river_customer_receipt.py --self-test`, and cross-repo `gpo_pillar_audit.py` pass with zero errors and immutable `contracts/`.
