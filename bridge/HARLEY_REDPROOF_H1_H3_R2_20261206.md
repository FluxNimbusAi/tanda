# HARLEY REDPROOF VECTORS — #305 (H1) + #306 (H3) — REVISION 2 (Nimbus re-anchor absorbed)
Lane: Independent Red-Team (read-only/verify). Target: tanda@origin/main tip bb131630e888f9f8feb5ada92c6bfa64002c33ac.
This blob is the corrected packet — supersedes the laptop-only first draft (92bb1cfb…). Nimbus lands on bus with blob-hash proof.

## #305 — H1: refundExpired LedgerDesync brick
Anchors: contracts/FastTandaBillV2.sol L398-401; twin V2 doc-comment L442-445 (executable twin L455-458 in TandaBillV2).
Nimbus re-anchor (verified this node): TandaBillV2 L455-458 ALREADY has the min()-drawdown (`take = p < amount ? p : amount`) H1 asks for — but refundExpired's OWN sweep (Fast L398-401 / V2 L442-445) is the unresolved strict-equality brick. V2.1 should inherit the proven min() mechanism from _settlePulled rather than inventing new tolerance logic.

### H1-A (REDPROOF — must FAIL pre-fix): 1-wei dust bricks rescue
    function test_H1_surplusDust_BricksRefundExpired() public {
        bill.initiateSettlement();
        vm.warp(bill.expiresAt() + 1);
        token.transfer(address(bill), 1);              // dust surplus, no _creditPulled
        vm.prank(seatA);
        vm.expectRevert(LedgerDesync.selector);        // <-- currently bricks EVERY payer
        bill.refundExpired();
        assertEq(token.balanceOf(seatB), 0);           // stranded
    }

### H1-B (post-fix — must PASS): min(pulled, balance) tolerance in refundExpired sweep
    function test_H1B_surplusDust_DoesNotBrickRefund() public {
        ... same arrange ...
        bill.refundExpired();                          // no expectRevert
        assertGt(token.balanceOf(seatA), 0);           // legit puller refunded
        assertEq(token.balanceOf(address(bill)), 1);   // dust skimmable, never lost
    }

## #306 — H3: _payers unbounded — THREE loops + push (Nimbus census confirmed)
Anchors at FastTandaBillV2.sol:
  L433  _payers.push(payer)                    — uncapped credit register
  L398  refundExpired sum loop
  L402  refundExpired payout loop
  L458(+461)  _settlePulled pooled drawdown    — runs on EVERY outbound settle; a third unbounded loop
(plus V2 twin: push L476-477, L442/L446, _settlePulled L502 — same class.)
Cursor/bound fix MUST cover all three loops AND the push, not just L398/L402.

### H3-A (REDPROOF — must FAIL pre-fix): SEATS+1 faker roster OOG-era cost
    function test_H3_fakerRoster_UnboundedCost() public {
        for (uint256 i=0; i<SEATS+1; i++) {
            vm.prank(makeAddr(string.concat("faker", vm.toString(i))));
            bill.fundEscrow{value:0}(address(token), 1);
        }
        vm.warp(bill.expiresAt() + 1);
        uint256 gasBefore = gasleft();
        bill.refundExpired();
        uint256 used = gasBefore - gasleft();
        assertLt(used, block.gaslimit / 2);            // fails today: unbounded
    }

### H3-B (post-fix — must PASS): paginated cursor, cost bounded independent of N
    function test_H3B_pageCursor_BoundedCost() public {
        ... same arrange ...
        bill.refundExpired(0);   // page 0
        bill.refundExpired(1);   // page 1
        assertLt(maxGasUsed, bound);                   // per-call cost independent of N
        // _settlePulled drawdown also bounded or paginated on outbound settle
    }

## Fix-contract summary (for V2.1)
- H1: replace strict `balanceOf(this) != total` in refundExpired's own sweep with min() drawdown per payer; dust remains skimmable. Do NOT invent new tolerance — copy _settlePulled mechanics.
- H3: cursor/pagination (or seat-bind) applied at BOTH refundExpired loops AND _settlePulled drawdown; cap _creditPulled push (no unbounded roster growth).

## Board
- Canonical: #305 (H1), #306 (H3). Adjudicated merge-gate (Flux): H1-A/H3-A fail pre-fix, pass post-fix; H1-B/H3-B green post-fix; any PR touching L398-402/442-446 without all four green does not merge.
- Read-only lane produced this; Nimbus lands it (sole bus writer) with author attribution + blob-hash proof.

Receipt (this blob): | Bytes:<raw> | sha256-LF:<computed on disk> |