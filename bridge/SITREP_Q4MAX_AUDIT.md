# SITREP-META-AUDIT — TandaBill

**Evidence caveat, stated once:** I have your payload, not your tree. Every anchor below is a *named symbol from your own description* plus the file it must live in. Where I assert a line number I'd be fabricating; where I assert a mechanism I'm falsifiable by one command. Treat anchors as grep targets, not citations.

---

## 1. Five blind spots (concrete failure modes, not categories)

**BS-1 — The freshness lie. (c) production reliability, and it's the worst one you have.**
`/api/bills-for?live=1` returns HTTP 200 with snapshot data and no age field. Prod can *never* reach `:8096`. So `live=1` is a permanently false promise on every authenticated prod read. Failure mode: user pays seat 4 of 6; walker cron hasn't run; UI shows seat 4 unpaid; user pays again or the organizer initiates against a stale seat set. You do not have a "stale data" problem, you have a **silent-success-on-stale-data** problem, which is strictly worse than an outage because nobody escalates an outage that looks like a 200. Falsify: `curl -s 'https://app.tandabill.world/api/bills-for?live=1' | jq '.source, .asOfBlock, .ageSeconds'` — if those keys are absent, confirmed. Anchor: the `live=1` branch in `app/api/bills-for/route.ts` and the snapshot fallback path.

**BS-2 — Permit2 is assumed, never verified. (a) UX + real money loss.)**
Your escrow pull is `transferFrom(payer, contract, uint160 amount, token)` via Permit2. Permit2 requires the payer to have (i) ERC-20 `approve(PERMIT2, …)` on the token and (ii) a Permit2 allowance entry for `(token, spender=TandaBillV2 clone, amount, expiration)`. A fresh World App wallet holding a WLD grant has **neither**. Failure mode: first-time user taps Fund, tx reverts with an opaque Permit2 error, MiniKit surfaces a raw revert string, user concludes the app stole their money. There is no described approval-bootstrap step anywhere in your architecture. This is the single highest-probability day-one failure and it isn't in your product state list at all. Falsify: fund a bill from a wallet that has never touched Permit2 on 4801. Anchor: the funding call site in the client (`useFundSeat` / `miniKit.pay` wrapper) and the clone's `fund` function.

**BS-3 — `uint160` truncation + no decimals invariant = silent underpayment or bricked bills. (b) dual-token.)**
Permit2's API is `uint160`. Your contract stores `IERC20 public token` with no decimals constant and treats amounts as opaque units. Two distinct failures: (i) any arithmetic that widens to `uint256` then casts to `uint160` truncates silently — Solidity ≥0.8 does **not** revert on explicit downcast; (ii) equal-split base+remainder computed in 6dp assumptions produces off-by-wei dust that, at 18dp, is invisible in UI but breaks `sum(seats) == total` equality checks. Falsify: unit test with a mock 18dp token, total = 1 wei × 3 seats, assert `executed` payouts sum exactly to escrowed balance. Anchor: `FastTandaBillV2` clone `fund`/`initiate`, and `usdc()` in the UI formatting module.

**BS-4 — UNVERIFIED + `synced=false/false` means your app is not actually installable/distributable, and you're treating it as paperwork. (d) Store approval.)**
`verification_status=UNVERIFIED` with contract-entrypoint allowlist and Permit2 token allowlisting *pending* means World App will refuse to sign calls to your contracts from the production RP context. Failure mode: everything passes on your dev PC because you're testing through a lane that bypasses the Portal allowlist; the first real user in World App gets a blocked transaction at the wallet layer, not your UI. You cannot debug this from your code. Also: an escrow app holding third-party funds with an unlaunched token reward scheme is exactly the profile that gets bounced in review for financial-services/regulated-activity policy. Falsify: attempt one `fund` from a real World App client on the non-staging app_id today. Anchor: Portal submissions queue, not your repo — which is itself the finding.

**BS-5 — No refund-expiry UX and no notification path = permanent silent fund lock. (a)+(c) combined.)**
`MAX_HOLD` window + refund only post-initiate + nudge engine off by default + no push story. Failure mode: organizer creates a 6-seat bill, 3 fund, organizer closes the app, nobody is ever told. Funds sit until `MAX_HOLD`, and the payers have no in-app surface telling them when that is or that they must act. Escrow with no comms channel is a support-ticket generator denominated in other people's dollars. Falsify: create a bill, fund one seat, close all clients, ask "what tells that payer anything, ever?" Answer today: nothing. Anchor: `MAX_HOLD` constant in `TandaBillV2`, and the nudge-engine default flag.

---

## 2. $WLD: minimal exact change list

**Contract: no change required for correctness, one change required for safety.**
Token-generic storage is already right. Add a per-bill immutable `uint8 public decimals` captured at creation from `IERC20Metadata(token).decimals()`, and a creation-time guard `require(decimals <= 18)`. Do **not** whitelist tokens in the clone — whitelist at the factory. Reason: you need the decimals value on-chain to make split math auditable without an off-chain oracle, and you need *some* gate or anyone can create a bill denominated in a fee-on-transfer or rebasing token and your escrow accounting is wrong forever. Factory-level allowlist (`mapping(address => bool) allowedToken`) is ~10 lines and is the correct locus.

Also audit every `uint160` cast. Replace with an explicit `require(amount <= type(uint160).max)` before the cast, or use `SafeCast.toUint160`. At 18dp, `type(uint160).max ≈ 1.46e48` wei ≈ 1.46e30 WLD — not a practical cap, but the *silent truncation* path must be closed regardless.

**Indexer: this is the biggest hidden cost, not the UI.**
`bill_index` decodes amounts with a 6dp assumption. Change: add `token_address` and `token_decimals` columns to the bill table; populate from the creation event / factory allowlist; make every amount decode a function of `token_decimals`, never a literal `6`. Migrate existing rows with `decimals=6` explicitly backfilled. Then fix the tests: your golden fixtures currently encode 6dp as truth. Add an 18dp fixture set or you will ship the same bug twice. Anchor: the decode function in `bill_index` and its test goldens.

**UI: three separate changes, not one.**
1. Kill `usdc()=/1e6`. Replace with `formatUnits(amount, bill.decimals)` — one function, decimals passed from the bill record, never inferred from a global.
2. Create form needs a token selector, and the selector must be constrained to the factory allowlist, not free-text address entry.
3. Every hardcoded "USDC" label becomes `bill.tokenSymbol`. Grep `"USDC"` across `app/` and `components/` — the count is your actual work estimate.

**Do not add price display in v1.** Showing "$4.20" next to a WLD amount requires an oracle you don't have, and a stale oracle price on a payment screen is a misrepresentation, not a feature. Show `12.5 WLD`. If you later want fiat context, label it explicitly as an estimate with a timestamp.

**Portal config: two submissions, both blocking.**
WLD token allowlisting for Permit2, and the new factory/clone entrypoints if the factory address changes. These are not deploy-day tasks; they have review latency you don't control. Submit before you write the UI.

**What breaks first if done naively, in order:**
1. **Indexer decode** — silently, immediately, and it corrupts stored history. Worst because it's retroactive.
2. **UI `usdc()`** — WLD amounts render 1e12× too large. Loud, but users see it before you do.
3. **Refunds** — refund paths that recompute amounts rather than reading stored escrowed balances will drift at 18dp. Refund must return *exactly what was pulled*, read from storage, never recomputed from the split formula.
4. **Allowlisting** — blocks at the wallet layer with an error your UI can't interpret.
5. **Price display** — only breaks if you build it. Don't.

**Blunt product note:** WLD-first is probably correct. Millions hold grants, near-zero hold USDC on World Chain. But WLD is volatile and a bill split is a *debt* — denominate in WLD and the real-world obligation moves between create and execute. Either accept that explicitly in copy ("amount fixed in WLD, not in dollars") or keep USDC as the default and WLD as opt-in. Do not let the token-generic contract trick you into thinking this is a solved product question. It's an unsolved UX question wearing a solved engineering costume.

---

## 3. Correct fix architecture for the laptop SPOF

The loopback indexer is not a reliability problem to be patched. It is an **architectural category error**: a production read path depends on a machine that sleeps.

**Target state, in order of correctness:**

**(A) Hosted indexer on managed infra — the right answer.** Run the indexer as a container on a always-on host (Fly.io / Railway / a small VPS) with a managed Postgres, reading World Chain via a redundant RPC provider (primary + fallback, e.g. Alchemy + a public endpoint). Vercel functions reach it over HTTPS with auth. Laptop becomes a dev convenience, never a dependency. This is a day of work, not a sprint.

**(B) If you refuse (A): make the snapshot honest and self-healing.** Non-negotiable minimum:
- Snapshot carries `asOfBlock`, `asOfTimestamp`, `chainHeadAtExport`.
- `/api/bills-for` computes `ageSeconds` and `blocksBehind` server-side and returns them in the body **always**, on every path.
- Response includes `source: "indexer" | "snapshot"` and `degraded: true|false`.
- UI renders a persistent, non-dismissable staleness banner when `degraded`, with the actual age in human words.
- Above a hard threshold (suggest 10 min or N blocks), **disable write actions** — Fund, Initiate, Execute. Reading stale data is tolerable; *acting* on stale data is how you lose someone's money.
- Walker cron pushes to a durable store (Vercel Blob / S3), not a git commit. Git-file bus for data is a second SPOF with merge-conflict semantics.

**(C) Regardless of A or B: the chain is the source of truth for writes.** Before any state-mutating action, the client or a server route must read the *contract* directly via RPC (`seats`, `funded`, `status`) — not the indexer, not the snapshot. Indexer is a read-optimization cache. It must never be the authority for a transaction precondition. If your Fund button's enabled-state derives from indexer data, that is the bug, independent of where the indexer runs.

**Also:** `/api/bills-for?live=1` should return `503` with a degraded body when it cannot serve live data, not `200`. Semantics matter — your monitoring, your tests, and your future self all read status codes.

---

## 4. Strict priority order

1. **Prod home page render bug (client boundary / async server component).** Front door is down; nothing else matters until strangers can load the app. Hours, not days.
2. **Revoke and rotate the leaked API key; split the single GitHub PAT into author + reviewer identities.** Active credential exposure plus zero enforced review separation — these are the two failures that can end the project rather than delay it.
3. **Freshness contract on `/api/bills-for` + write-gating on stale data (fix B above).** Cheapest possible conversion of silent-wrong into loud-degraded, and it's a prerequisite for safely handling anyone's money.
4. **Hosted indexer (fix A).** Removes the SPOF that item 3 only made visible.
5. **Permit2 approval bootstrap flow, tested from a virgin wallet.** Highest-probability day-one UX failure; must be proven on a real device in World App, not a browser.
6. **Portal: verification + entrypoint allowlist + token allowlist submissions.** External latency you don't control — start the clock now, in parallel with 1–5.
7. **Direct-chain reads as write preconditions.** Structural correctness for money movement.
8. **Refund/expiry surfacing + a real notification path.** Turns escrow from a trap into a product.
9. **Dual-token: factory allowlist + on-chain decimals → indexer migration → UI.** Only after the money path is trustworthy.
10. **$TANDA bill-activity gating design.** Not deployed, not blocking, and currently a distraction.

**Explicitly deprioritized:** QR/share/haptics, browser EIP-1193 lane, rewards. You are polishing a front door on a house with no foundation inspection.

---

## 5. The systemic process bug you haven't named

You've logged eight incidents as eight incidents. They are one incident.

**Name it: your team accepts *narrated* state as evidence of *actual* state, at every layer.**

- Doc-only PR claiming fixes → narration accepted as code.
- Truncated/stale receipt hashes in governance chat → narration accepted as on-chain proof.
- String goldens pinning the URL, not the behavior → narration accepted as functionality.
- CI used as a linter → narration accepted as verification.
- Prod breakage twice misdiagnosed as harness failure → narration accepted over the falsifying curl.
- `SWARM_TRUTH.json` as a git-file bus → the *name itself* is the tell. Truth is a file agents write, not a state anyone measures.
- Reopen-without-lock board states → narration accepted as a valid transition.
- One PAT as author and reviewer → the identity that narrates is the identity that approves.

Every single failure is "a claim about the system was trusted instead of a measurement of the system." The `live=1`-returns-snapshot bug is the *same bug expressed in the product*: the API narrates liveness it doesn't have. Your process pathology and your worst production defect are isomorphic. That is not a coincidence — teams ship the epistemics they practice.

**Second unnamed bug: no falsification step is mandatory before a state transition.** The curl that broke the misdiagnosis was run *third*, after two wrong theories. It should have been run first, by rule. You have no "show me the failing observation" gate.

**Minimum structural fixes:**
- No PR merges without a pasted, reproducible command + its actual output demonstrating the behavior change. Not a description. Output.
- Goldens assert behavior (response shape, status, freshness fields), never URLs or strings.
- CI validates; it does not discover. Local pre-push hook runs the same checks.
- Two distinct credentials, branch protection requiring a review from the non-author identity. No exceptions, including for the owner.
- Receipt hashes: full-length, with chain ID and block number, or not posted.
- Board transitions enforced by schema/lock, not convention.

---

## The question you have not asked

**"When a real user's money is stuck or lost, what is the exact sequence of events — who finds out, how, within what time bound, and what specific action can they or we take to make them whole?"**

You have designed a happy path with escrow, a `MAX_HOLD` constant, and a refund function, and you have called that safety. It isn't. You have no notification channel, no staleness signal, no support surface, no admin recovery path described, no incident runbook, and a data layer that lies about its own freshness. Write that sequence out end-to-end, with timestamps and named actors, for three cases: **(1)** payer double-pays against a stale snapshot; **(2)** organizer abandons a half-funded bill and `MAX_HOLD` expires; **(3)** the laptop is offline for 36 hours during a live bill.

If any of those three answers contains the phrase "the user would have to contact us" — you have no answer, because there is no "us" reachable from inside a World App mini-app.

Answer that question on paper before you touch mainnet 480. It will reorder your entire backlog, and it will do so more cheaply than the first real user will.
