# V2_MINIAPP_UX_POLISH_TICKET — logged 2026-12-05, EXECUTION QUEUED POST-V1
Status: LOG ONLY. tanda-miniapp main frozen at acb287f1e; PR #284 held; zero work starts until V1 review clears. This ticket prevents the list from living only in chat.

## Post-V1 polish queue (Guru ruling §2.3, 2026-12-05)
1. **/proofs cards** — layered-dark treatment (match V2 glass discipline; cards must read depth, not flat).
2. **Split header** — separate brand zone from action zone (current single-row crush on 390px).
3. **Seat progress** — visible funded/total seat rail on bill detail (the existing V2 sandbox "3 of 4 paid" pattern, ported to app chrome).
4. **Worldscan pill** — one-tap explorer jump per settled item (chain-480 receipt transparency, law B3-adjacent).
5. **WLD without $** — currency copy: `0.20 WLD`, never `$0.20 WLD` (token ≠ fiat conflation; aligns with card truth law).
6. **Home single CTA** — one action per screen; demote secondary affordances to list rows.
7. **Pay verb** — "Pay" fleet-wide; retire "Lock"/"Confirm & Lock" from user-visible strings (ledger law B1).
8. **Pull-mode Step 3** — host-pull wording, "the host pulls — your share is already settled" (tw#22 canonical copy, already proven in playground).
9. **Retire streaks** — no engagement-streak mechanics in any surface copy (owner ruling already executed fleet-wide; miniapp copy inherits at first post-V1 touch).

## Acceptance gates when unblocked
- Every item ships with before/after 390×844 + 1440×900 renders per TANDABILL_CRAFT_LEDGER law B2 (glance-zone) and D1 (mobile floor).
- Copy diff reviewed against §3 compliance trap rules (no yield/rev-share drift — earned-behavioral wording only).
- Zero miniapp mutations to escrow logic; UI-only diff class (asserted by path-filter in PR check).
