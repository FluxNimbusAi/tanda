# M6 UX/VISION PRE-PR CHECK — qwen4-max Call 2/5 (fired 2026-12-03T02:37Z, cap verified via date -u)

Verdict: GO_WITH_FIXES. Full raw answer preserved in specialist_log.jsonl (JSONL law).

Blocking gates for the single M6 PR:
1. QR and copy-link encode BYTE-IDENTICAL URLs — one canonical absolute HTTPS URL
   `https://<host>/bills/<opaque-id>?invite=<short-token>`; opaque id, revocable join token,
   payout authority NEVER granted by invite token. Paste test in fresh session must render the bill.
2. QR client-render only from the same canonical string; server owns only id->bill resolution.
3. Split-math denominator = on-chain participant count at confirm time (not local chips);
   toggle-OFF preview and settled amount must match to the cent.
4. 'Split again' pre-fills a DRAFT only — a receipt screen must never be able to spend money.
5. MiniKit haptics behind capability gate; plain-browser path completes with zero console errors.
6. Contrast measured on rendered COMPOSITE backdrop: >=3:1 non-text UI, >=4.5:1 body text.
7. Share order: native sheet -> (AbortError = no fall-through) -> clipboard toast -> read-only input. Never stack sheet and toast.
8. ADD copy: one line stating who can see the circle on 'Split again' (contact-graph privacy).

Swarm-Card: t_b6e1d2f4
Executed-By: Flux
Adjudicated-By: d3b0m3n
