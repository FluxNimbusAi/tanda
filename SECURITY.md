# Security Policy — tanda

This is the settlement and escrow layer of TandaBill: the non-custodial
bill-escrow contracts (`contracts/`), the bill indexer (`services/bill_index.py`),
the notification nudge engine (`services/nudge_engine.py`), and the reproducible
deploy/verification lane. The user-facing World App mini-app lives in
[`FluxNimbusAi/tanda-miniapp`](https://github.com/FluxNimbusAi/tanda-miniapp).

One law governs every claim below: **the contract state is the only source
of truth about money — any off-chain surface that disagrees with it is a
bug.**

## Live Production Deployment — World Chain Mainnet (`chainId 480`)

TandaBill is live on **World Chain Mainnet (`chainId 480`)** holding real user
funds in per-bill EIP-1167 escrow clones:

- **`TandaRouter`:** `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6` — stateless
  Permit2 AllowanceTransfer payment rail; never custodies funds.
- **`TandaBillFactory`:** `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691` — deploys
  minimal-proxy EIP-1167 bill clones, enforces token allowlist (Circle USDC
  `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` and WLD
  `0x2cFc85d8E48F8EAB294be644d9E25C3030863003`), and exposes `isClone()` /
  `isBill()` verification.
- **`TandaBillV2` implementation:** `0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a` —
  shared logic target for EIP-1167 clones; escrow balances sit exclusively at
  individual bill clones (1-hour settlement safety window, 72-hour `MAX_HOLD`,
  pull-based `claimSettlement()`).
- **`Permit2` singleton:** `0x000000000022D473030F116dDEE9F6B43aC78BA3`.

Historical World Chain Sepolia (`chainId 4801`) rehearsal coordinates are
archived in `docs/DEPLOY_STATE.json`.

## Reporting a vulnerability

Email **tandabill-support@agentmail.to** with:

- the affected surface (contract function, router/factory path, indexer route,
  or engine routine) and exact reproduction coordinates
- a minimal reproduction on a **local Foundry fork or Anvil (`chainId 31337`)**
  (or isolated Sepolia `4801` rehearsal clone) — **never test against live
  Mainnet-480 bills or third-party user funds**
- the concrete funds-at-risk or authorization impact

We acknowledge reports within 72 hours. Triage is strictly by funds-at-risk:
anything that can divert, misattribute, or strand escrowed principal without
the rightful payer's or claimant's authorization is critical and outranks all
feature work.

## Scope

In scope:

- `contracts/` — `TandaBillV2.sol` (canonical escrow logic),
  `FastTandaBillV2.sol` (behavior-parity twin), `TandaBillFactory.sol`,
  `TandaRouter.sol`, `TandaRouterV2.sol`, `TandaRewards.sol`,
  `TandaToken.sol`, and `SafeERC20Minimal.sol`
- the bill indexer and its loopback/authenticated write surface
  (`services/bill_index.py`)
- the notification nudge engine and template renderer
  (`services/nudge_engine.py`)
- deploy scripts, CI toolchain pinning, and on-chain bytecode reproducibility
  checks (`tools/reproducible_build_check.py`)

Out of scope (by design, not dismissal):

- upstream Circle USDC, WLD, and canonical Permit2 contracts, plus World Chain
  sequencer infrastructure
- World ID / Orb attestation infrastructure
- rehearsal-only contracts on World Chain Sepolia (`4801`), which hold zero
  real-money value
- `TandaBill.sol` V1 — superseded pre-factory lineage (see
  `docs/SUPERSEDED_LINEAGE_README.md`)

## Multi-payer escrow status & known architectural boundaries

- **Live Chain-480 implementation (`0x7836...d95a`) is Phase-1 single-host
  scoped.** While `refundExpired()` returns escrowed funds per-payer via
  `pulled[p]`, the deployed v1-mainnet `TandaBillV2` implementation retains
  Phase-1 owner-fronted assumptions in `refundSettlement()` (unconfirmed
  settlement timeout refunds principal to `owner`), owner-assisted
  `rotateSeatWallet()` prior to freeze latches, and `initiateSettlement()`
  `expiresAt` refresh. Because deployed clones and `TandaBillFactory` on Chain
  480 are immutable (non-upgradeable by design), full multi-payer co-funding
  hardening (payer-attributed `refundSettlement`, strict self-only seat wallet
  rotation, unresolved-round `expiresAt` preservation, canonical router
  binding, and bare-implementation `initialize` lock) lands via a new
  `TandaBillV2` implementation + `TandaBillFactory` deployment before general
  multi-payer co-funded bills scale beyond Phase-1 single-organizer flows.
- **Allowlisted token invariant.** `TandaBillFactory` restricts clones to the
  pinned Circle USDC and WLD addresses on Chain 480; arbitrary fee-on-transfer
  or rebasing ERC-20 tokens cannot enter factory-created bills.
- **Indexer is eventually consistent and local-first.** Read surfaces may lag
  chain finality briefly during resync; on-chain settlement, pull-claims
  (`claimSettlement()`), and post-`MAX_HOLD` `refundExpired()` exits never
  depend on the indexer.
- **No external third-party audit yet.** Internal invariant fuzzing, twin
  parity suites, and proof receipts live under `test/`, `audits/`, and
  `proofs/`.

## Hardening already in place

- Every PR runs SHA-256-pinned Foundry (`v1.9.0`) `forge build` + full Foundry
  unit/fuzz/invariant suites, SSOT and C6 surface gates, and the Python
  regression suite in CI.
- `proofs/` binds test and deployment claims to machine-checkable receipts,
  including Mainnet-480 settlement and refund receipts
  (`proofs/mainnet480_settlement_receipts.json`,
  `proofs/mainnet480_d1_refund_receipt.json`).
- Local indexer HTTP endpoints enforce constant-time bearer verification
  (`hmac.compare_digest`), loopback `Host` DNS-rebinding guards, and
  cross-origin browser `POST` rejection.
- Key/portal rotation follows recorded ADRs (`docs/adr/`), and every commit is
  enforced by `2026-11-17.v1` provenance trailers (`provgate.py`,
  `tools/ci_provenance_gate.py`).
