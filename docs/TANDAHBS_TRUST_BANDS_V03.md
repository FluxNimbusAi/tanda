# TANDAHBS_TRUST_BANDS_V0.3 — Canonical Positive Sum Trust Inequality + 5-Band Caps (Nimbus draft, Guru ruling 2026-12-05; Flux gate pending)
Binds to HBS v0.2 lineage (f6f7e459… PASS + Harley markup 9dbde901f) and HBA_8004_SPEC_V0 §3b/3c/3d. Caps are USDC-per-bill, class-column = the maximum a wallet of that class may be party to in ONE bill at that band.

## 1. The Positive Sum Trust Inequality (PSTI) — normative statement
For any wallet w and any band Bk, an attack on the cap must be strictly unprofitable:
    payoff_breach(w, k)  <  forfeit(w)  =  at_risk_river(w) + stake_forfeit(w) + trust_devaluation(w)
implemented as the structural rule the Guru fixed: **band cap sits strictly below earned HBS value** — a wallet's cap is never larger than the honest activity that unlocked it. Consequences: (a) breaching a cap means burning more earned standing than the breach moves; (b) brand-new wallets cap at B1 by cold-start bounds (v0.2), so the exploit-floor for Sybil is >= real-world cost of distinct human activity per identity; (c) honest counterparties always gain because caps only bind capital-at-risk, never settlement rights (72h exit + claim law untouched by bands).

## 2. Band table (locked caps, Guru 2026-12-05)
| Band | Label | Human | BiStander | HBA (agent) | Gate to enter band |
|---|---|---|---|---|---|
| B1 | first trust | 50 | 25 | 0 | default / cold start (n=low-history) |
| B2 | steady hands | 250 | 100 | 0 | HBS ≥ θ2 sustained |
| B3 | proven pattern | 1,500 | 300 | 150 | HBS ≥ θ3 + 4 clean epochs |
| B4 | anchor status | 5,000 | 500 | 750 | HBS ≥ θ4 + comeback-or-longevity arc |
| B5 | full faith | 15,000 | 500 | 2,500 | HBS ≥ θ5 + distinct-counterparty breadth ≥ δ5 |
Hard invariants (not tunable):
- **BiStander absolute ceiling 500** — the column saturates from B4 on; unverified humans never exceed 500/bill in any band. Verification (World ID) is the only key to B5-sized human activity; provisional ledger unlocks retroactively per A3 (one-time, capped).
- **Standalone-bot permanent cap 250** — an agent with NO human sponsor (no A5 mandate) is frozen at B2-human-equivalent ceiling 250 forever, and only via fees-into-river; the HBA column (150/750/2,500) exists ONLY under a live sponsored mandate. Revoke (RT-H5) drops the agent leg to 0 instantly mid-bill.
- **HBA per-bill cap ≤ min(mandate cap, band column, rolling-24h window / n)** — RT-H3 rolling windows compose multiplicatively with bands, never additively.
- θ2..θ5, δ5 = SYMBOLIC until canonical supply model lands (§6.1 DEFER-BY-DESIGN continuity: bands bind by structure, not numerics).
- Per-bill cap binds on escrow TOTAL; a 3-seat B2 bill funds at most 250 together, not 250 each.

## 3. Color/UI contract for V3Guru's Trust Band Calculator & Attack Simulator
Obsidian Black #0B0B0F canvas / paper White, five tiers expressed as: Zima Blue #1E6FD9 = earned trust level (band fill), Barbie Pink #F278B9 = human spark (World-ID-verified markers, comeback-arc glints), Bitcoin Orange #F7931A = Chain-480 proof links (every band decision shows its tx/receipt anchor). Never: rank-leaderboard chrome, tier shame colors (dignity law — cold start renders as quiet B1, not red).

## 4. Attack simulator surface (Harley targets, pre-registered)
- Break BiStander 500 ceiling: serial B4-band BiStander bills under window math; countermeasure = absolute column ceiling is CODEC-level, not band-derived (invariant 1).
- Roll RT-H3 24h windows: sub-cap bursts at window edges; countermeasure = rolling window + epoch net (T2 cycle cancel).
- 10% sponsor stake grind: sponsor farms stake-return via fast clean expiries; countermeasure = stake accrues river-forfeit risk only in breach case; warm-up RT-H4 optional; A2 proportionate redemption makes stake-farming non-multiplicative.
- A2 redemption edge: band-boundary value pumping before redemption snapshot; countermeasure = redemption window sampled across ≥3 epochs, not one.

## 5. Open items
1. Flux gate (this doc = the gate packet for bands).
2. Xixi: B1 cold-start + BiStander-500 copy pass (warm, zero-judgment phrasing) — feeds fw FAQ next touch.
3. Supply model binding (θ numerics + κ_c) at §6.1 unblock.
4. V3Guru simulator results fold into v0.4 as one ship.
