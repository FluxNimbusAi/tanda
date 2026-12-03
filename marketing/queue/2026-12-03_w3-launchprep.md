# Queue — 2026-12-03 · W3 launch-prep (PR #229, head 3adc534e6)

Status: staged for human edit. Nothing here is posted anywhere without Daniel's pass.

## What actually shipped (verifiable)

- Home now reads the live indexer rung: a funded bill shows on Home 0.15s after the
  indexer row flips (measured, via=indexer-http). Logged-out visitors keep the
  settled-proof bar under the hero.
- Launch switch is one env var: every chain string (names, RPCs, disclaimers, legal
  copy) derives from `src/config/chainProfile.ts`. The CI grep gate fails a mainnet
  build that leaks any testnet string. Today: 84 shipped files scanned, 0 hits.
- Four fixes from Daniel's phone walk: dead avatar-pill removed, one-line greeting
  replaces the giant user card, proof bar re-sited below the hero, double border off
  the hero card.
- Card borders lifted to 7.41:1 / 7.30:1 against the app background (was 1.28:1 —
  invisible outdoors; the phone walk caught it, not the test suite).

## Media (390x844, uncached, same build as PR head)

- `w3_signedin_final.png` — signed-in Home: greeting line, live escrow card
  ("$4.50 yours in escrow" + open bill), 5-tab bar.
  sha256 757346529b015185e82c2c79544a887e60fefab1ab9f58a03731ee0fa03c957d (22,245 B)
- `sim_bills_480.png` — the same build compiled for World Chain mainnet (chain id 480):
  zero testnet strings rendered. Proof the cutover is a flag, not a scramble.
  sha256 77458f34f3205f25bf5b5090e8c43374b4ea89806cebeab02ff065e3c9828be1 (26,248 B)

## Drafts (edit freely, kill freely)

### X — build log (short)
> Home used to refresh on indexer cadence. Phone-funded bills now show 0.15s after
> the write lands — measured, not estimated. The last few days were mostly deleting:
> the giant user card, a dead pill nobody could explain, and every hardcoded chain
> name. Launch cutover is one env var and a CI gate that fails if we lie.
> (pair: w3_signedin_final.png)

### X — craft/proof (medium)
> Shipped a build flag today that swaps the whole app between testnet and mainnet:
> names, RPCs, even the legal wording. A grep gate scans 84 files and fails the build
> on a single stray string. Screenshots are from the mainnet-compiled binary itself.
> Boring infrastructure is a feature.
> (pair: sim_bills_480.png)

### Telegram changelog (tester channel)
> This week on TandaBill:
> - Bills you fund on your phone appear on Home seconds later (was: cache cadence).
> - Home is a working screen now, not a brochure: one-line greeting, your live
>   escrow total, tap-to-open cards. Sign-out moved to Profile where it belongs.
> - Borders lifted so you can actually read them in daylight.
> - Behind the scenes: mainnet launch is now one config flip, verified by a build
>   that renders with zero testnet strings.
> Next: QR at the table, one-tap share, "split again" with the same circle.

## Notes for the human pass

- Per VOICE_GUIDE: no announce-isms, receipts above adjectives, screenshots real.
- Do not mention $TANDA rewards timing (contract pre-audit-close, Gate-4 scope).
- Signed-out browser state on live prod still needs one phone screenshot from
  Daniel's walk — that's the only visual we couldn't capture honestly (headless
  sandbox can't finish World App's SDK probe).
