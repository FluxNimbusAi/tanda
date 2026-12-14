# TandaBill by FluxNimbusAi: Scientific Foundations, Behavioral Economics, & Web3 Application Architecture Specification (`V1`)

> **Classification:** PhD-Level HCI, Behavioral Economics, & Distributed Systems Specification  
> **Prepared for:** FluxNimbusAi Core Engineering, Executive Cabinet (`Chambers I–III`), & Autonomous AI Orchestration Pipeline  
> **Application Target:** TandaBill Ecosystem (`TandaHBS Wallet Trust Score`, `TandaBill Escrow`, `TandaSave x Morpho`, `$TANDA Proof-of-Contribution`)  
> **Governance Status:** Ingested under Wave 112 (`t_9d113001`) · Reconciled with `VISION_NORTH_STAR` 4-Pillar Law & `scripts/ssot.json`

---

## Executive Summary

Designing a peer-to-peer (P2P) financial and split-bill application capable of handling complex multi-party financial logic (itemized splitting, proportional tax and tip, recurring cultural circles/*tandas*, multi-rail settlement, and productive reserve vaults) while retaining the intuitive immediacy of consumer mobile finance presents an acute human-computer interaction (HCI) paradox. Complexity typically scales linearly with cognitive friction; however, consumer retention in financial applications demands near-zero cognitive load.

This specification establishes the empirical, scientifically validated psychological, ergonomic, and systems-level fundamentals required to govern TandaBill's high-retention consumer and agent experience. It translates these behavioral laws into a non-custodial Web3 architecture on World Chain (`480`) and codifies an executable, deterministic **AI Development Checklist & 4-Step Pre-Commit Reflection Loop** governing autonomous and human engineering across all `FluxNimbusAi` repositories.

---

## Sovereign Constitutional & `VISION_NORTH_STAR` 4-Pillar Reconciliation Matrix

Every autonomous agent and human engineer applying this specification MUST observe the following constitutional bindings over generic industry examples:

| Scientific Specification Mechanism | TandaBill Live Constitutional Binding (`VISION_NORTH_STAR` & `ssot.json`) |
| --- | --- |
| **Pillar 1 — Cold-Start Identity & Counterparty Safety (`TandaHBS Wallet Trust Score`)** | Zero-wallet 6-chain behavioral trust lookups on open surfaces before connecting a wallet. Dynamic bands `B1–B5`: Verified PoH Human `$50–$15,000` USDC, Guest `$25–$500` USDC (`saturating cleanly at B4`), Sponsored / ERC-8004 Bounded AI Agents `<= $250` standalone ceiling. Zero pay-to-boost mechanisms; clean settles advance standing honestly. |
| **Pillar 2 — Zero-Custody Checkout Purity (`TandaBill — Human + Multi-Agent Settlement Rail`)** | Isolated per-bill escrow contracts on World Chain Mainnet (`480`) settling strictly in **`USDC` and `WLD` only** with a **`$0.00` (`0 bps`) live protocol fee**, 5-minute exact-amount Permit2 approvals, one-tap pull payouts (`claimSettlement()`), and penalty-free `72h` self-rescue (`refundExpired()`). `$TANDA` never touches split checkout. |
| **Pillar 3 — Productive Reserves (`TandaSave x Morpho` Isolation)** | Generic "yield-bearing float" principles map strictly to the live **TandaSave x Morpho Reserve Vault** (`/save`, `TandaSave.sol`, transparent `FEE_BPS=500` / `5%` reserve performance fee). TandaSave copy and fee disclosures remain **strictly isolated on `/save`** and must never inject non-zero fee strings onto `$0.00` TandaBill split checkout surfaces. Cross-chain ERC-7683 intent solvers and shielded ZK/FHE pools are classified as **Phase-3 `[HUMAN_GATE]` Architecture Blueprint** until audited and ratified. |
| **Pillar 4 — Variable Rewards Without Dark Patterns (`$TANDA Proof of Contribution`)** | Replaces generic gamified engagement loops with verifiable **Circle Completion Milestones**, fixed `33,000,000` `$TANDA` River PoC weights (`98%` River Vault / `2%` 104-week POL / `0%` Founder & Team, `FounderExcluded()`), and **Stage-6 Co-Builder Public PR Attribution (`KZ-SHIPPED-*`)**. Strictly **`no streaks`**, `0` click-farming HBS points on raw taps, and no manipulative countdown scarcity. |
| **Invisible-Chain Novice Default (`Section 4.1`)** | Primary consumer screens speak human financial semantics (`@username`, `USDC`, `$0.00 fee`, `one-tap claims`, `72h automatic refund`) with zero raw `Gas`, `Gwei`, `Nonce`, `Seed Phrase`, `RPC`, `Revert`, or raw `0x...` hex strings. Verifiable Chain-480 contract proofs (`claimSettlement()`, `refundExpired()`, `/proofs`, Explorer links) remain one tap away inside collapsed Progressive Disclosure drawers. |

---

## Part 1: Empirical & Scientific Foundations of High-Retention Financial UX/UI

### 1.1 Cognitive Load Theory (Sweller) & Progressive Disclosure

Human working memory holds roughly $4 \pm 1$ chunks of novel information simultaneously (Cowan, 2001). Cognitive Load Theory distinguishes:

- **Intrinsic Load:** Inherent mathematical difficulty (multi-seat bills, tax/tip ratios, cultural circle rotation).
- **Extraneous Load:** Interface friction (cluttered tables, raw hexadecimal addresses, confusing ledger terminology).
- **Germane Load:** Productive effort building an accurate mental model (*"Funds sit in isolated per-bill escrow; at 72h anyone stalled auto-refunds"*).

**3-Layer Progressive Disclosure Architecture:**
1. **Primary Layer (Novice Default, `<= 4` clusters):** Presents only **Who**, **How Much**, and **Seats/What For**. Equal split is pre-selected by default.
2. **Secondary Layer (Contextual Expansion Drawer):** Collapsed `<details>` panel opened on explicit intent, exposing natural-language split intent parsing, proportional tax/tip calculations, and deterministic round-robin penny ordering without leaving page context.
3. **Tertiary Layer (Pro / Proof Mode):** Verification links (`/proofs`), contract invariants, 6-chain score forensics, and bounded AI agent mandates (`ERC-8004`) accessible within two taps.

### 1.2 Quantitative Laws of Human-Computer Interaction (Psychophysics)

- **Hick-Hyman Law (Decision Latency):**
  $$T = b \cdot \log_2(n + 1)$$
  Every unnecessary button on a transactional screen logarithmically increases decision paralysis. **Mandate:** Restrict primary action areas to **one dominant CTA** and `<= 3` primary navigation pathways.
- **Fitts's Law (Motor Ergonomics):**
  $$MT = a + b \cdot \log_2\left(\frac{2D}{W}\right)$$
  Primary transactional triggers (`Start Split`, `Confirm`, `Check Standing`, `Run 30s Sandbox`) must reside in easy reach with touch targets **`>= 48 x 48 px` (`min-h-[48px]`)** for primary actions (`>= 44 px` minimum on compact utility chips) to prevent motor errors during monetary decisions.
- **Doherty Threshold (`< 400 ms` System Feedback):**
  Perceived flow peaks when interactive feedback renders inside `< 400 ms`. Because on-chain execution spans seconds, interfaces decouple `< 100 ms` local state rehearsal/optimistic feedback from asynchronous settlement tracking (`useUserOpStatus`).

### 1.3 Behavioral Economics of Social Money

- **Mental Accounting (Thaler, 1985) & Pain of Paying (Prelec & Loewenstein, 1998):** Group money transfers trigger heightened insular/social friction.
- **Asymmetric Loss Aversion (Kahneman & Tversky):**
  $$U(x) = \begin{cases} x^\alpha & \text{if } x \ge 0 \\ -\lambda(-x)^\beta & \text{if } x < 0 \end{cases} \quad (\lambda \approx 2.25)$$
  **Design Mandate:** Frame reminders calmly around **group balance completion and shared harmony** via neutral, system-mediated notifications (e.g., *"TandaBill reminder: Friday Dinner ($24.00 USDC share) closes in 4h — $0.00 fee with 72h automatic refund"*), eliminating interpersonal "social tax" and strictly banning aggressive debt vocabulary (`OVERDUE`, `DEBT`, `PENALTY`, `DEFAULTED`, `YOU OWE`).
- **Fogg Behavior Model ($B = MAP$) & Ethical Retention Loop:**
  Behavior occurs when Motivation ($M$), Ability ($A$), and Prompt ($P$) converge:
  1. *Trigger:* Real shared bill, cultural circle meetup, or peer standing invite link (`?who=@handle`).
  2. *Action:* Low-friction entry via `/learn` 30s sandbox, `/circles` rehearsal, or `/create`.
  3. *Ethical Feedback:* Transparent settlement proof, honest TandaHBS standing progression, `24h` human/Swarm support replies, and public Co-Builder PR attribution — with **`no streaks`** and `0` click-farming rewards.

---

## Part 2: Non-Product Foundational Pillars

### 2.1 Calibrated Positive Friction & Idempotency
Security ceremony scales proportionally with financial risk:
- **Micro & Everyday Splits (`< $100.00 USDC eq.`):** Clean single-passkey/wallet approval flow with instant preview and zero redundant modal loops.
- **High-Stakes Splits & Group Commitments (`>= $100.00 USDC eq.`):** Deliberate confirmation ceremony displaying exact recipient shares, `0.00` fee certainty (`$0.00`), and the `72h` automatic refund guarantee before signing.
- **Idempotency & Auditability:** Every split creation, intake ticket, and settlement preserves deterministic receipts and exact-once state recovery.

### 2.2 Metcalfe's Law ($V \propto n^2$) & Cold-Start Single-Player Utility
A split app fails if every dinner guest must complete full verification before trying a split.
- **Single-Player Utility:** A single user can rehearse splits on `/circles` or `/learn`, inspect any peer `@username` or `0x` wallet on `/` without signing in, share QR / deep links, and include unverified Guest friends (`$25–$500` USDC bounds) alongside World ID Verified Humans (`$50–$15,000` USDC) in the same escrow contract.

### 2.3 Debt Graph Simplification & `BigInt` Mathematical Integrity
1. **Min-Cash-Flow Debt Graph Simplification:** Across a group expense graph $G = (V, E)$ with circular or multilateral balances ($N$ participants), compute vertex net balances in integer atomic units and clear debtors against creditors in **`<= max(0, N - 1)` total settlement transfers** while preserving itemized provenance.
2. **Integer-Only Monetary Arithmetic (`BigInt`):** IEEE-754 floating-point math (`Number * 100`, `float`, `double`) is banned for currency computations. Scale all currency operations in `BigInt` base units (`10^6` micro-USDC, `10^18` wei for `WLD`, or `10^2` atomic cents) with **deterministic round-robin penny remainder allocation** ($r \in [1, n-1]$ atomic units rotated cleanly by round index so $\sum \text{Shares} \equiv \text{Total}$ on every bill).
3. **Proportional Tax & Tip Allocation:** When participants claim unequal item subtotals, tax and tip scale proportionally rather than evenly:
   $$\text{Total}_i = \text{Items}_i + (\text{Tax} + \text{Tip}) \times \left(\frac{\text{Items}_i}{\sum_{j=1}^{n} \text{Items}_j}\right)$$
   Remainder cents from integer division are allocated deterministically by largest fractional numerator tie-broken by rotated seat order.

### 2.4 Progressive Verification & Privacy Defaults
- **Progressive Verification Tiers:** Low-friction Guest participation (`$25–$500` USDC, `0.40x` provisional trust credit unlocking `1.0x` on retroactive World ID verification) scales naturally to Verified Human `B1–B5` bands (`$50–$15,000` USDC).
- **Default Financial Privacy:** Counterparty balances stay off public feeds; TandaHBS returns only protective comfort bounds and redacted summaries without exposing private net worth or raw PII (`u_<16hex>` pseudonyms in lifecycle storage).

---

## Part 3: Translating Scientific FinTech Fundamentals to Web3 Architecture

| Layer | TandaBill Implementation & Roadmap | Scientific / UX Justification |
| --- | --- | --- |
| **Client Presentation** | Next.js 15 / React 19 mobile-first Mini App (`60fps`, optimistic instant math, `< 5ms` deterministic NL split parser, localized `EN/ES/PT/ID`) | Satisfies Sweller Chunking (`<= 4` clusters), Fitts (`>= 48px` primary CTAs), & Doherty Threshold (`< 400ms`). |
| **AI Intelligence Layer** | Deterministic `< 5ms` NL Split Intent Parser (`"Split dinner 180 with @sam and @maya tax 12 tip 24"`), Gate-0 AI Sentinel + Guard-4 DLP airlocks | Removes Extraneous Cognitive Load while preventing prompt injection & outbound data leaks. |
| **Identity & Trust** | World App MiniKit 2.0, World ID V4 Proof-of-Humanhood, EIP-6963 Desktop Wallets, `@username` resolution, 6-chain TandaHBS standings | Removes seed-phrase anxiety; stops Sybil/wash rings mathematically (`0` extractable advantage). |
| **Account & Execution** | World Chain (`480`) EIP-7702 / Smart Account rails, 5-minute exact-amount Permit2 approvals, Bounded ERC-8004 Sponsored Agent mandates (`<= $250` standalone) | Eliminates unlimited token approvals and uncalibrated gas UX leaks. |
| **Core Protocol Contracts** | `TandaBillV2.sol` / `FastTandaBillV2.sol` (non-custodial per-bill escrow, `claimSettlement()`, `72h refundExpired()`), `TandaSave.sol` (`Morpho` reserves), `TandaRiverVault.sol` (no-admin genesis) | Unlocks trustless group escrow + verifiable reserves with permissionless exit guarantees. |
| **Phase-3 `[HUMAN_GATE]`** | Cross-chain ERC-7683 intent solvers & ZK/stealth balance confidentiality pools (research specification only; requires explicit owner audit & vote prior to mainnet activation) | Protects future multi-chain UX without diluting current Mainnet (`480`) audit focus. |

---

## Part 4: FluxNimbusAi Deterministic Master Checklist & 4-Step Pre-Commit Loop

Every PR modifying UI, math, lifecycle orchestration, or contracts MUST pass all applicable checks below prior to merge:

### Module A: Cognitive UX, Ergonomics & Progressive Disclosure
- [ ] **Chunking Audit (`<= 4` clusters):** Does every primary screen display at most 4 top-level informational clusters without crowded sub-tables?
- [ ] **Fitts's Law (`>= 48 px`):** Do primary transactional CTAs satisfy `min-h-[48px]` with sufficient spacing?
- [ ] **Hick-Hyman Focus:** Is there a single unmistakable primary CTA and clean progressive navigation?
- [ ] **Progressive Disclosure:** Do split surfaces load in Equal Split Novice Default, tucking tax/tip, NL intent, penny rotation, and verification proofs inside clean collapsed drawers?
- [ ] **Calibrated Positive Friction:** Are transactions `< $100` frictionless while `>= $100` splits explicitly surface recipient totals, `$0.00` fee certainty, and `72h` rescue guarantees?
- [ ] **Asymmetric Loss-Aversion Framing:** Are all reminders calm, system-mediated, and free of aggressive debt vocabulary (`OVERDUE`, `DEBT`, `PENALTY`, `DEFAULTED`, `YOU OWE`)?

### Module B: Social Graph, Cold-Start & Multi-Party `BigInt` Math
- [ ] **Zero Float Monetary Math:** Are all currency computations strictly pure `BigInt` (`10^6` micro-USDC / `10^2` cents / `10^18` base units)?
- [ ] **Deterministic Penny Conservation:** Does unequal division rotate $+1$ atomic cent across seats deterministically so $\sum \text{Shares} \equiv \text{Total}$?
- [ ] **Proportional Tax & Tip Engine:** Does tax + tip distribute proportionally by item subtotal rather than naively dividing equally?
- [ ] **Min-Cash-Flow Debt Graph Simplification:** Does multilateral ledger netting reduce $N$ participants to $\le \max(0, N - 1)$ net transfers?
- [ ] **Zero-Wallet Cold-Start Path:** Can a first-time non-crypto guest test `/learn`, `/circles`, or standing lookup `/` without installing a wallet or exposing secrets?

### Module C: Web3 Execution, Approvals & Asset Purity
- [ ] **Exact-Bound Permissions:** Are approvals scoped to the exact bill total with a 5-minute window (zero unlimited ERC-20 approvals)?
- [ ] **Checkout Purity:** Do bill checkouts settle strictly in `USDC` or `WLD` at `$0.00` (`0 bps`) protocol fee with zero `$TANDA` or TandaSave fee leakage?
- [ ] **Agent Mandates:** Are AI agent flows bounded by `<= $250` standalone caps, sponsored human mandates, and instant `revoke()` controls?

### Module D: Smart Contract Security & Protocol Invariants
- [ ] **Checks-Effects-Interactions (CEI) & Transient Reentrancy Guards** enforced across all escrows and vaults.
- [ ] **Solvency Invariant** continuously fuzz-tested (`> 10,000` Foundry runs):
  $$\text{ContractAssetBalance} \ge \sum_{u \in \text{Users}} \text{ClaimablePrincipal}_u + \sum_{u \in \text{Users}} \text{ClaimableYield}_u$$
- [ ] **Permissionless Self-Rescue (`72h refundExpired()`):** Any stalled seat can recover `100%` of unallocated principal directly on-chain.

### Module E: Behavioral Funnel Velocity & Retention Telemetry (`agentmail-receiver`)
Track pseudonymous (`u_<16hex>`) funnel health via `user_lifecycle_manager.py --kaizen-report` (no raw PII, no click points):
- [ ] **Time-to-First-Split (`TTFS`):** Target **median `< 45 seconds`** from first arrival to first split creation/rehearsal.
- [ ] **Guest-to-User Conversion Rate:** Target **`> 35%`** of cold Guest arrivals claiming verified or persistent participation.
- [ ] **24-Hour Split Settlement Velocity:** Target **`> 80%`** of created group splits settled within 24 hours.
- [ ] **Feedback Closure SLA:** **`100% < 24h`** Guard-4 human-dignity response with public `KZ-SHIPPED-*` PR attribution when merged.

### 4-Step Pre-Commit Reflection Loop (Mandatory Before Opening Any PR)
Before committing or pushing code, every autonomous agent runs:
1. **Novice vs. Power Test:** *"Can a first-time non-crypto visitor grasp and complete the primary happy path in one glance without instructions, while an advanced host finds proportional tax/tip, penny ordering, or contract proofs within two taps?"*
2. **Cognitive & Web3 Leak Scan:** *"Did any blockchain implementation detail (`Gas`, `Gwei`, `Nonce`, `Seed Phrase`, `RPC`, `Revert`, or raw `0x...` hex) or non-zero TandaSave copy leak onto a TandaBill novice checkout screen?"*
3. **Edge-Case Financial Determinism Check:** *"What happens on prime/uneven splits (`$100.00 / 3`, `$10.07 / 8`, `0.10 + 0.20`), proportional tax/tip rounding, circular `A->B->C->A` debt graphs, or a seat stalling past 72 hours?"*
4. **Security & Invariant Check:** *"Are all monetary paths integer-safe (`BigInt`), idempotent, bounded (`<= $15,000` human / `<= $500` guest), compliant with `ssot_check.py`, and stamped with valid `provgate` trailers (`Executed-By` + `Swarm-Card`)?"*
