# W3 GATE-4 — BILL-ACTIVITY-GATED STREAK DESIGN (t_5bac2e5a)

Design-only. Contract scope rides the Gate-4 cutover card t_d81d8e4c (D1-D4), NOT a hot patch.
Source ruling: Flux BILL-ACTIVITY-GATED (t_3f4403d7 lineage) — engagement-only streaks are
farmable by construction. Canonical bus: bridge/SWARM_TRUTH.json anchor.c6.

## 1. Gating predicate (the law, stated as code would be)

A UTC day counts toward `streakDays[user]` iff, at `checkIn` time, a BILL ANCHOR exists for
(user, day) where day = block.timestamp/86400:

    anchor(user, day) :=
        (a) user was bill owner OR payee-seat participant in >=1 bill whose init/seat/join/settle
            event timestamp falls in `day`, OR
        (b) user funded or settled a seat (token leg materialized) in `day`.

    credit day  <=>  anchor(user, day) == True
    else        ->  no-op success (never a revert: app-signer relays must stay cheap; emit
                    event StreakNoAnchor(user, day) so the UI can explain the skipped day).

Anchors are read, never trusted blindly: off-chain lookup (indexer) supplies candidate tx/event
set; on-chain confirmation is the fallback oracle (§3, touchpoint 2). A day is only creditable
after chain-confirmed anchor — indexer rows alone are advisory.

## 2. Idempotency — rides appSigner, zero new signature surface

TandaRewards.sol:235 already binds `msg.sender == user || msg.sender == appSigner`
(appSigner at :97, law §B.2). Same-day re-call hits the `day == lastCheckInDay` branch
(:246-248) = no double credit. App-signer relay batches per (user,day); the anchor predicate
is deterministic for a (user,day) pair, so relays stay idempotent with no nonce/state added.

## 3. The four touchpoints Gate-4 must flip atomically

1. CONTRACT — `checkIn(address user)` (TandaRewards.sol:233): insert anchor gate before the
   :244 streak branches; first-day rule (:244-245) must ALSO require anchor (fresh users cannot
   seed a streak with a bare call). Tier claims (§B.3, :259+) need no change — they read
   streakDays, which now only contains bill-active days.
2. INDEXER — bill-anchor lookup: bill_index (services/bill_index.py, live DB repo-root
   bill_index.db, served at :8096; rung /api/bills-for?address= already live-verified) gains
   `?day=<utc-day>` anchor resolution OR rewards service queries chain directly via verified
   selectors: SeatAdded topic0 4e34be87… (uint256,address,uint64) and BillInitialized 24dc5ada…
   on clone (WALKER-LAW, live-verified 11-30). Alchemy getLogs window law: <=100 blocks per
   query — day-bucket lookups must page.
3. STREAK LEDGER — migration: every existing `streakDays` value was earned under
   engagement-only law. Policy options (Gate-4 decides): (A) grandfather-and-freeze — existing
   streaks stand, all FUTURE day credits require anchor; (B) re-audit backfill — replay each
   credited user-day against anchors, rebuild streak from last anchored day. A is recommended:
   cheap, no retroactive loss on users, farmability window closes at cutover. Document the
   chosen option in the cutover receipt BEFORE flip.
4. COPY — D4 atomic flip: 26 copy strings + 10 constants (anchor.c6) updated to "earn streak
   days by settling bills together" law in the SAME commit as the flip — never a copy lag.

## 4. Cross-check vs anchor D-list (gate4 t_d81d8e4c owns sequencing; this doc feeds it)

- D1 CI-wire: anchor-gate tests must run in required rollup before cutover PR is pressable.
- D2 allowlist: portal allowlist packet (app_d3f03e8b…) is phone-test-gated; streak copy lands
  only after flip — no pre-announcement.
- D3 case: selector/case law — copy checks are case-insensitive (C6 v2 precedent @9b64b3a).
- D4 26copy+10const atomic-flip: touchpoint 3.4 above IS the D4 work item; single commit.

## 5. Out of scope (explicit)

No contract code, no migration script, no PR vehicle in this card — Gate-4 cutover (t_d81d8e4c)
consumes this design when it activates. M6 single PR (nimbus/m6-polish, live WIP observed
2026-12-03 03:59Z) has zero overlap with these files.
