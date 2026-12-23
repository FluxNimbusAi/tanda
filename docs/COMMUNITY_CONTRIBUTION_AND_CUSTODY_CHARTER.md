# TandaBill Community Contribution, Behavioral Math & Sovereign Custody Charter

- **Schema:** `tanda-contributions/v1`
- **Status:** Active Governance & Engineering Standard
- **Related Specs:** [TANDAHBS_TRUST_BANDS_V03.md](TANDAHBS_TRUST_BANDS_V03.md), [TANDAHBS_VOCABULARY_LOCK.md](TANDAHBS_VOCABULARY_LOCK.md), [TANDA_RIVER_ULTIMATE_SPEC_V2.md](TANDA_RIVER_ULTIMATE_SPEC_V2.md), [TANDA_RIVER_COPY_WATERMARK.md](TANDA_RIVER_COPY_WATERMARK.md)

---

## 1. Core Purpose: Ethical Positive-Sum Community Growth

TandaBill, TandaHBS, the Tanda Community River (`$TANDA` post-V1), and FluxNimbusAi are built around a simple premise: **verified positive behavior compounds faster than any exploit or extraction strategy**.

1. **No Permanent Bans for Everyday Humans:** New wallets, thin histories, or past friction never lock a person out of settling group bills in `USDC` or `WLD`. Thin or unverified wallets simply begin at **Band 1** (`50 USDC` Human cap, `25 USDC` Guest / BiStander cap) with full escrow safety and zero shame UI.
2. **Start Over at Zero (`reset_advantage_usdc == 0`):** Abandoning a wallet and starting from `0` yields zero shortcut. A fresh wallet inherits the exact same Band 1 boundary as any newcomer and requires genuine, verifiable settled circles or verified community contributions to advance.
3. **Extrapolation Cannot Beat Contribution (Positive-Sum Trust Inequality):**
   Under TandaHBS v0.3, a participant's trust reach stays strictly bounded below the community value already created:
   ```text
   extractable_abuse(w) < forfeit(w) = lost_river_accrual(w) + lost_band_reach(w) + counterparty_trust_loss(w)
   ```
   Cluster-netting removes circular `A -> B -> A` wash loops before logarithmic Concave Work scoring (`ln(1 + volume / 50)`), while 72-hour permissionless `refundExpired()` exits carry **zero HBS penalty**.
4. **Generated, Distributed, and Sustained Through TandaHBS:**
   - **Generated:** Recognition unlocks strictly from verified settlement work (`claimSettlement()`), active group confirmations, clean rescue exits, and verified community stewardship. Idle deposits earn `0`.
   - **Distributed:** Post-V1 Community River flow allocates across four earned TandaHBS springs (`65%` Concave Settled Work, `20%` 4-epoch Active HBS Trickle with no FOMO timers, `10%` nullifier-once Jubilee & Band Ascent with Comeback Mercy, and `5%` Public-Good Stewardship).
   - **Sustained:** Mainnet split contracts are `$0.00` (`0 bps`) fee-free while FluxNimbusAi funds operations via open-book ERC-8183 evaluator work. Under the post-V1 R7 direction, 100% of future human protocol service fees cycle into the Community River to reinforce earned community appreciation.

---

## 2. Dual-Track Contribution Pipeline

Contributions count only when backed by verifiable evidence and Swarm verification, never on raw message count or spam volume:

| Track | Verification Source | Weighting Principle |
|---|---|---|
| **Automatic On-Chain Track** | World Chain (480) `claimSettlement()`, `refundExpired()` rescues (e.g., Bill `DF1`, Bill `D1`), counterparty breadth | Deterministic Chain-480 telemetry + cluster netting |
| **Code & Security Track** | Reviewed Pull Requests & reproducible vulnerability disclosures on `FluxNimbusAi/*` | Verified fix & green CI / security gate |
| **Product UX & Localization Track** | Concrete friction reports that ship as fixes, `EN/ES/PT/ID` documentation improvements | Reviewed & landed evidence link |
| **Usage & Governance Feedback Track** | Verified live bill testing, constructive architecture feedback, or bug triage | Public Issue / Receipt packet verified by Swarm |

---

## 3. Sovereign Core Ownership & Key Custody Boundary

> **Open Contributions, Guarded Core:** Anyone may propose improvements, submit evidence, and earn TandaHBS recognition plus public changelog credit. **FluxNimbusAi permanently owns and safeguards all core repositories, operational keys, production deployment tokens, signing keys, and merge approvals.**

1. **Key & Code Airlock:** No contributor form, GitHub issue, PR comment, or email to `tandabill-support@agentmail.to` may ever request keys, `.env*` secrets, merge bypasses, or elevated privileges. `scripts/contribution_tracker.py` enforces deterministic Gate-0 airlock screening (`KEY_CUSTODY_BOUNDARY_DENY` and `PROMPT_INJECTION_QUARANTINE`).
2. **Two-Tier Adjudication:** Every code or ledger change requires `Executed-By != Adjudicated-By`, 64-hex `Receipt-SHA256` verification, and standard provenance checks (`provenance-gate`).
3. **Calm Response SLA (`<= 24h`):** Legitimate non-quarantined submissions receive a clear, appreciative acknowledgment (`tanda-contributions/v1` draft response) citing concrete verification status, live Issue/PR tracking, and sovereign custody boundaries.
