# M4 — True Multi-Seat Circles on /create (t_fb046b3a Part 2)

Source: owner directive 2026-12-02 (thread <REDACTED>), distilled by Nimbus=builder.
Flux = reviewer + press. Builds on #211 (merged) + preserved WIP branch
nimbus/m4-multi-seat.

## Product law
- Tap resolved @username results to ADD active participant chips → roster of
  up to 5 seats (UI cap; contract allows MAX_SEATS=256 — copy must never claim
  a contract limit).
- Each chip: remove ×, duplicate guard (alreadyIn → no-op + input clear).
- Live per-seat share preview (people-aware: Total ÷ seats) — #211
  honest-total law survives; "per seat" vocabulary ban survives.
- Plain-English escrow receipt directly above the submit button:
  who's in the circle, per-seat share, contract-enforced release/refund,
  micro-rounding honesty line.

## Contract truth (FastTandaBillV2.sol, verified on-disk 2026-12-02)
- initialize(IERC20 token, address creator, address[] calldata initialSeats) —
  factory-only; seats pushed atomically; DuplicateSeat/TooManySeats guards;
  emits SeatAdded(uint256 seatId, address wallet indexed, uint64 joinedAt)
  = topic 4e34be87 (WALKER-LAW).
- createBill(address token, address[] seats) on the factory forwards
  (token, creator=caller, seats) — UI wire: createBillData(seats[0], seats)
  encodes createBill(address,address[]) = 3e 6e 4b 24-prefixed selector lane
  with USDC + seat array. Signer IS the creator seat.
- fundEscrow(uint256) / fundEscrowFromPermit2(uint256): any payer, pull-based,
  escrowBalance accumulates — funding is NOT per-seat-locked at create time.
- initiateSettlement(): owner-only; splits ALL unsettled expenses equally among
  ACTIVE seats: base = total/n, remainder r → first r seats get +1 wei
  (micro-USDC). Roster frozen after first initiation (SettlementInitiatedAlready).
- confirmSettlement(id) → SettlementFullyConfirmed → 60s window →
  executeSettlement(id); refundSettlement(id) available after MAX_HOLD=120s
  if never fully confirmed. Auto-confirm edge: none — single-seat still needs
  explicit confirm.
- addSeat/removeSeat/rotateSeatWallet: owner-only, pre-settlement.

## S3 state machine (UI copy must never outrun)
draft → funded → verified (all seats confirmed) → settled  |  refunded
- "escrow held until everyone confirms, else refundable" — TRUE.
- "each seat escrows X at create" — FALSE (pull-based funding). Banned.

## Goldens (src/app/__tests__/m4MultiSeat.golden.test.ts)
M4-1 roster add/remove/dedupe+clear · M4-2 wire=whole circle ·
M4-3 people-aware math · M4-4 44px a11y pills · M4-5 ready gate counts circle ·
M4-6 receipt above submit, contract-truth copy · M4-7 honest roster line.

## Battery + proof gates (before PR)
npm run verify:ci green (tsc, lint, vitest, goldens, e2e --mock, next build);
390×844 glass screenshots of empty/1-chip/full-circle states;
qwen4-max stateless audit = Call 2/5, JSONL-logged (specialist_call.py);
then PR → Flux review + cross-merge.
