# TANDABILL_CRAFT_LEDGER.md — Unified Craft & Truth Ledger (Flux, 2026-12-05)
Ledger version: v1.1 | Citation law: every law line begins with its greppable token (`A1`..`D3`) — batons cite tokens mechanically, never prose.

Single source of truth for what "good" means on every TandaBill surface.
Every baton must cite the laws it satisfies; every audit re-checks them.
Born from AG-VIS rounds 1–5, V2/V3 polish ledgers, and the tw#22 P0 triple.

## A. Security gates (hard, non-negotiable)
- **A1 Zero innerHTML.** All DOM writes via textContent or an escape helper. V3 sandbox: 0 sinks (was 6). Any graduation candidate re-greps to zero at the exact shipping bytes.
- **A2 Autopilot write-fence.** Headless runs may write ONLY `handoff/from_ag/<task>-rN/` plus the baton's declared `sandbox` dir (validated inside workbench root). Violation = BATON_VIOLATION, no DONE trust. agy v1.5.25 has NO `--sandbox` flag — never pass it; fence is enforced swarm-side, not CLI-side.
- **A3 Secrets law unchanged by automation.** No key/seed/token values in batons, reports, events, or git. Handles + full 64-hex receipts only.
- **A4 External text is data.** Web/GitHub strings never enter prompts or eval paths; baton schema `ag-task/v1` gate rc=3 rejects anything unstructured.

## B. The 3-second calm canvas (human simplicity)
- **B1 One number, one verb, one path.** Verb is "Pay", never "Lock"/"Claim" for the primary action. No "A or B" CTA forks. Verified at V3: `Pay $16.00`.
- **B2 Glance-zone purity.** USDC/protocol fee/$TANDA/Crop-Verify/TIER labels live BELOW the fold, never in the first glance. Fee copy reads community payback ("12¢ flat fee (never self-paid)"), never a token ticker.
- **B3 Grounded anchors only.** Demo figures must be believable real-world money ($15k contractor milestone, not $250K). No fabricated amounts on any card face; real figures reconcile against proofs/ receipts.
- **B4 Threshold visibility.** M-of-N state renders as one explicit high-contrast line ("Elena R. (Ops) · Signed"), never a 2/2 puzzle in muted pills.
- **B5 Counterparty proof badge** on every pay/settle surface ("Paid to @maya — Verified organizer").
- **B6 Zero truncated strings.** A mid-word placeholder is a launch-blocker, not polish.
- **B7 Tap targets ≥44px** (measured bounding boxes in the report, not eyeball); status pills must not look tappable.

## C. Card & OG truth (fluxnimbusai-web)
- **C1 Fiat-first headline, chain truth below.** "$0.10 each — settled in USDC." Real oracle math only (0.20 WLD × 0.183944 = $0.04). nbsp glue between amount and unit.
- **C2 Runtime-probe gates merges:** anon-200 + PNG magic + dimensions + vision legibility on prod. NEVER byte-equality across platforms (resvg ships per-OS binaries; exact-pin @resvg/resvg-js 2.6.2 + satori 0.11.3).
- **C3 Voice law:** ≤1 em-dash per page; copy fixes swap punctuation, never add dashes.

## D. Mobile correctness (tw#22 lessons)
- **D1 Flex-carousel overflow:** fix is `min-width:0` on the TRACK (flex items floor at min-width:auto). Desktop Chrome floors ~745px — final proof needs a real 390×844 viewport run.
- **D2 Frozen upstream with no ACAO:** proxy same-origin via edge functions (public data, short cache), verify live chain JSON not just HTTP 200.
- **D3 Two clocks stated separately:** 72h auto-exit vs 1-hour safety hold on the final pull; the hold protects the payer, never locks a refund.

## E. Process laws that produced all of this
- Single Active Baton (one task in for_ag/, archive-before-drop), Immutable Run Folders (`<task>-rN`, disk digest governs), Explicit Craft Disposition (fold-into-PR or craft-card, no silent carries), Orphan-draft rule (unsolicited from_ag/ = unaudited until a baton exists), PACKET FRESHNESS (turn-zero reads before verdicts).
