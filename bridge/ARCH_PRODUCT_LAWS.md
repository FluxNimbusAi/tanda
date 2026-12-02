# ARCH — The Two Product Laws (canonical, card t_e2e1d799)

Owner directive 2026-12-01: unify the architecture beneath the five symptoms, do not
patch five screens. This file is the single authoritative statement; surfaces cite it.

## LAW-1 — One Source of Truth
Every screen renders from a single state oracle. The escrow contract event log (Sepolia
4801) is authoritative for any funded bill; local storage holds ONLY pre-funding drafts,
labeled non-authoritative. Explorer row, Home, and /bills/[id] can never disagree.

- Staleness rule: a cached on-chain read is valid <=15s / 1-block. Past that it is
  "stale" and MUST NOT render terminal labels (executed/settled).
- Every displayed status carries source + age: "on-chain, 3m ago" / "local draft" /
  degrade to "unknown". An unlabeled read is a defect, not a UI choice.

Landed evidence: M1 PR #214 @7db65287d (single selector, block-desc render order,
one-source census). M2 PR #215 @f15350d9e (nav oracle counts slash as Home; ModeGate
renders EmptyState, never a lying LiveExplorer).

## LAW-2 — One Honest Affordance
No money affordance renders active unless auth AND contract state permit it.
Button truth mirrors reality before a finger touches it.

- Active == (authenticated) AND (contract lifecycle permits the action) — both gates
  evaluated against LAW-1's oracle, re-checked at click time, not at render time only.
- Dead ends are defects: every inactive affordance carries the reason and the next
  human step (M2 wallet dead-end humanization, @f15350d9e).
- Jargon wall is a dishonest affordance: EIP-6963-class copy must be stranger-plain
  (M2); >=44px touch target (M1) — an affordance a thumb can't trust isn't honest.

## Route identity
One tab = one world: Home owns the root (/), /home does not exist as a second world;
cold visits redirect (M2 double-tap ghost dies by construction @f15350d9e).

## Obligations this law places on the remaining milestones
- M3 (lifecycle + brand mark, in build): every lifecycle step's button follows LAW-2;
  every status label follows LAW-1's source+age format. No new screen invents a third
  state representation.
- M4 (queued): proofs/showroom surfaces cite the oracle, never a snapshot copy, for
  any live claim; historical proofs keep their pinned receipts (immutable record is a
  source of truth for the past only).

## Verification anchors
- Provenance: this doc folds t_1s0ulaw1/t_1s0ulaw2 clauses (CoS convergence) verbatim.
- Close-out surfaces named: / (served prod chunk page-80477bda5c87d76a.js carries
  /guide + 0xdc44845b, prod dpl_4mpCvuXyjXsW9PsA3YBCXHHQRXRz), /guide (HTTP 200),
  /bills (single-selector census @#214).
