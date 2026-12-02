# Specialist journey critique (qwen4-max, 2 calls 2+3/5)

## call1 (head 6d193ea45, 708in/1600out, truncated pre-S1)
A1-A5 contradictions + hesitation map captured in session; see transcript.

## call2
## S1 — Collapse routing to one bill-state surface

- **Delete `/home` as a distinct route.** Redirect cold `/home` → `/bills`; render onboarding *inside* the bills surface when `seats.length === 0`, not as a separate destination. Kills D4 by construction (one URL, two empty-states).
- **Make every settled bill reachable from the default list**, sorted by `settledAt desc`. Remove the hero-link-only path; hero becomes a shortcut, never the sole index. Kills D6.
- **Gate button affordance on capability, not theme.** Pink-active styling may only bind to an enabled handler; disabled = desaturated + reason tooltip. Kills D2 at the component layer (`Button.tsx`, disabled-prop contract).

## S2 — Make copy assert only what chain confirms

- **Replace logged-out "transaction failed" with "Sign in to split."** Failure copy must require an actual reverted tx hash; no hash, no failure string. Kills D1 (`MoneyButton` guard before any status text).
- **Reconcile promise vs primitive:** either ship multi-payee in `/create` or rewrite copy to "per-seat settlement, one payee per seat." Do not advertise circles the escrow (`4801`) cannot express. Kills D5.
- **Stamp every displayed status with source + age** ("on-chain, 3m ago" / "local draft"). No naked "executed"/"draft" labels. Prerequisite for D3 fix below.

## S3 — One settlement truth, refund leg included

- **Model each seat as a state machine**: `draft → funded(escrow 4801) → verified(World ID) → settled | refunded`. Refund is a first-class terminal, not an error toast.
- **Bind World ID verification per seat**, not per bill; block `settled` until every seat resolves `verified` or `refunded`.
- **Raise brand-mark contrast to WCAG AA** independent of state; dim ≠ disabled. Kills D7 (`BrandMark` token, not opacity hack).

---

## Unified state model — **Chain-Anchored Bill State (CABS)**

**One source:** the escrow contract (`4801`) event log is authoritative for any bill that has a funding tx. Local storage holds *only* pre-funding drafts and is explicitly labeled non-authoritative.

**Staleness rule:** a cached on-chain read is valid for **≤ 15s or 1 block, whichever is shorter**; past that it is `stale` and MUST NOT render a terminal label ("executed"/"settled"). Explorer cache and page cache read the *same* selector, so they can never disagree — D3's "executed vs draft 0/4" becomes structurally impossible because there is no second source to contradict.

**Derived UI rule:** *render exactly one state per bill, chosen by authority rank* — `on-chain fresh > on-chain stale (show spinner + last-known + age) > local draft`. A bill with a funding hash can **never** display `draft`; a bill without one can **never** display `executed`. Every label carries `(source, age)`. This single rule kills D3 (contradiction) and D4 (route divergence), because both surfaces project the same ranked state rather than owning private copies.
