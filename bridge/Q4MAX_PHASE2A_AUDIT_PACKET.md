# Q4MAX CALL 5/5 — STATELESS SOLIDITY SECURITY & ARCHITECTURE AUDIT
## Unified Phase 2A: TandaRouter + Permit2 AllowanceTransfer + $WLD/USDC (pre-code)

**Contract of this packet:** you have this payload, not our tree. Every path below is a
grep target in a named repo at a named ref, never a citation you must trust. Your findings
must be falsifiable by ONE command against the described design. Output: strict JSONL,
one object per finding: {id, severity(P0|P1|P2), area, claim, falsifier, fix}. No prose outside JSONL.

## System context (self-contained)
- Product: TandaBill — group escrow splits ("tandas") as a World App mini-app.
- Chain: World Chain Mainnet 480 (paymaster-sponsored user gas; ZERO testnet for listed apps).
- Tokens: USDC (6 dec) default + $WLD (18 dec) opt-in. $TANDA loyalty token NEVER in payment rails.
- Existing lineage (audited, live on 4801, promotion pending): clone-per-bill contracts
  (EIP-1167 clones, ~45-byte delegatecall forwarders) behind a factory. Anchor:
  FluxNimbusAi/tanda@main contracts/TandaBillV2.sol L326 + contracts/FastTandaBillV2.sol L282:
  `IPermit2Transfer(PERMIT2).transferFrom(payer, address(this), uint160(amount), address(token));`
  (Permit2 canonical address 0x000000000022D473030F116dEEeC9736cE28Bc48 assumed; verify.)
- World MiniKit v2 platform law: SignatureTransfer UNSUPPORTED. Only AllowanceTransfer
  (approve-bundled) or standard ERC-20 approve (World App auto-revokes post-tx).
  sendTransaction resolves userOpHash (NOT tx hash); resolution upstream:
  developer.world.org/api/v2/minikit/userop/{h}.

## LOCKED Phase 2A architecture (audit THIS, do not redesign)
1. ONE static contract **TandaRouter** = the sole Mainnet-480 Contract Entrypoint registered
   in World Developer Portal (dynamic per-bill clone addresses CANNOT be portal entrypoints —
   World App blocks non-allowlisted sendTransaction targets; this was the day-one wall that
   forced the redesign).
2. ALL user writes route through TandaRouter: create, fund, confirm, execute, claim, refund.
3. Funding lane (the core, Guru-locked 2026-12-03):
   - Bundled sendTransaction ops = [permit2.approve(token, TandaRouter, amount, expiration=0),
     router.fundFrom(user, billClone, amount, token)].
   - **TandaRouter is BOTH the approved spender AND the ONLY caller of
     permit2.transferFrom(user, billClone, uint160(amount), token).**
     Rationale (the kill-the-revert law): Permit2 checks allowance[from][token][msg.sender];
     a clone-side transferFrom with spender=TandaRouter ALWAYS reverts InsufficientAllowance.
   - Funds flow user -> billClone atomically. ZERO custody in TandaRouter (it never holds
     tokens; no recovery-balance design wanted).
   - Router enforces BEFORE pulling: factory.isClone(billClone); factory token allowlist
     {USDC,WLD}; on-chain decimals registry for the token (uint8 stored at allowlist time;
     UI formatUnits(amount, bill.decimals)).
   - Router notifies clone via router-only callback (clone checks msg.sender == router) with
     EXPLICIT ACTOR (user) passed as arg + on-chain balance-delta verification
     (clone escrow increased == claimed amount; revert otherwise).
   - Router MUST NOT be upgradeable/proxy (frozen bytecode = stable portal entrypoint);
     access control: stateless forwarder, no owner-privileged fund path.
4. Clone (TandaBillV2 lineage) gains: msg.sender==router guard on fund-callback; refunds
   return EXACT stored pulled amounts (no recomputation); MAX_HOLD refund escape retained
   (initiatedAt + MAX_HOLD opens refund door; execute gate fullyConfirmedAt + WINDOW).
5. Portal Permissions same pass: Permit2 Tokens whitelist (USDC, WLD) + Contract Entrypoints
   (TandaRouter ONLY) — missing = backend invalid_contract block.

## Audit questions you must answer explicitly (each = JSONL finding, even if PASS)
A1. AllowanceTransfer semantics: any path where approve(amount, expiration=0) + bundled
    fundFrom can leave a STALE unlimited router-allowance (World App auto-revoke is
    post-tx-success only)? Failure UX on bundle partial-execution: op1 lands, op2 reverts?
A2. uint160 truncation: totalExpenses/escrow math at 18-dec $WLD — enumerate every cast site
    the design implies and demand the overflow guard pattern (Solidity >=0.8 explicit cast
    does NOT revert).
A3. Router callback trust: clone relies on msg.sender==router for actor truth — replay/id
    confusion risks (same (user,amount) applied twice? need nonce/sequence or tx-scoped
    idempotency key?). front-running fundFrom with same args by different caller — who pays?
A4. approve-before-transfer: race where a newer approve (smaller amount) lands inside the
    same block bundle; permit2 (from,spender,token) allowance is LAST-WRITE-WINS — confirm
    bundle ordering (same userOp) makes it safe or demand exact-value approve.
A5. isClone factory check: TOCTOU if factory clone registry changes (rotate-capable
    forwarder era has factory() getter + rotation); stale-era clones (factory-v2 vs w10)
    both must be reachable or explicitly rejected.
A6. Decimals registry: governance of allowlist entries (who can add tokens; USDC redeploy on
    480; WLD canonical 0x2cFc85d8E48F8EAB294be644d9E25C3030863003 — verify at audit time).
A7. Zero-custody claim: prove no path tokens can sit in TandaRouter (rebase check: does any
    fallback/refund leg route through router balance?). If any does, P0.
A8. Refund-exactness vs router-pull ledger: clone stores pulled amounts — must store
    per-seat units in TOKEN units as pulled (router callback passes them); any drift = P0.
A9. Portal/web3 surface: userOpHash-only world (no tx hash pre-mining) — every status,
    receipt, and explorer link in the design must resolve via userop endpoint; flag any
    waitForTransactionReceipt-shaped logic implied.
A10. Kill-switch/liveness: static non-upgradeable entrypoint + frozen logic — what happens on
    discovered bug (router cannot be migrated without portal re-registration + synced flip;
    define the incident path: factory halt creates? clones drain? users exit via MAX_HOLD?).

## Ground rules
- Statelessness: do not ask for files; every mechanism needed is above. Where you need a
  value (Permit2 addr, WLD addr), mark the finding NEEDS-VERIFICATION + falsifier command.
- Severity discipline: P0 = money loss/lock or day-one revert; P1 = degraded trust/UX at scale;
  P2 = hygiene. Zero speculative findings — every claim falsifiable in one step.
- You are adversarial: your job is to find the guarantee this design breaks, not to approve it.
