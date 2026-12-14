# TandaBill by FluxNimbusAi: Scientific Foundations, Behavioral Economics, & Web3 Application Architecture Specification

- **Prepared for:** FluxNimbusAi Core Engineering & AI Orchestration Pipeline
- **Application Target:** TandaBill (Complex Social & Programmable Split-Bill Financial Protocol on World Chain 480)
- **Classification:** PhD-Level HCI, Behavioral Economics, & Distributed Systems Specification
- **Governance Tier:** Chamber III Constitutional Standard (`cso_security` + `cic_guru` + Joint Acting CEOs `Flux` & `Nimbus`)

---

## §0. CSO & CIC Sovereign Constitutional Reconciliation Matrix

> **Mandatory Superseding Guardrails (`tanda-hbs-ssot/v1`, `HBS_CONSTITUTION.md`, `VISION_NORTH_STAR.md`):**
> Before any autonomous AI agent or engineer implements Parts 1–4 below, every design decision MUST obey TandaBill's live constitutional invariants and **Lane-4 `[HUMAN_GATE]`** safety boundaries. Where generic industry references appear in Parts 1–3, the constitutional rules below govern production code across all 14 `FluxNimbusAi` repositories:

| Specification Domain | Generic FinTech / Web3 Pattern in Report | Binding TandaBill Constitutional Law & Security Boundary | Enforcement Gate |
| :--- | :--- | :--- | :--- |
| **1. Fee & Token Purity** | Stablecoin micro-fee deductions (`USDC`/`USDT`/`PYUSD`) or fee rebates | **Sacred `$0.00` (`0 bps`) TandaBill Checkout Law:** TandaBill split/escrow checkout charges **`$0.00` (`0 bps`)** and settles strictly in canonical **`USDC`** (`6` decimals) and **`WLD`** (`18` decimals) on World Chain (`480`). `TandaSave` Productive Reserves carry a transparent `FEE_BPS = 500` (`5%`) reserve micro-fee on `TandaSave` surfaces only — zero non-zero fee strings on TandaBill split surfaces. `$TANDA` NEVER touches checkout or Permit2 allowances. | `scripts/ssot_check.py`, `hci_scientific_gate.mjs` |
| **2. Habit Loops & Copy Ethics** | Gamified streak counters or micro-rebate perks | **Anti-Dark-Pattern & SSOT Copy Law:** Zero streaks, zero daily-login hooks, zero leaderboards, and zero promotional perk dark patterns (`scripts/ssot.json` hard ban). Variable rewards rely strictly on **group harmony, verified Proof-of-Contribution (PoC) receipts, and dignity-first social confirmation**, with zero third-party credit-bureau trademarks in outbound copy (`comms_airlock.py`). | `scripts/ssot_check.py`, `comms_airlock.py` |
| **3. Positive Friction & Permit2 Bounds** | `< $100` instant biometric tap; `>= $100` / `>= $500` `1.2 s` Hold-to-Confirm | **Calibrated Ceremony + `SC1–SC10` Exact-Bound Permit2:** Standard splits `< $100` (`< 100_000_000` micro-USDC) use instant 1-tap biometric confirmation; splits `>= $100`, macro commitments `>= $500`, or multi-seat programmable escrows trigger a `1.2 s` (`1200 ms`) tactile Hold-to-Confirm displaying exact outflow and **`Fee: $0.00`**, backed by single-bill exact-amount 5-minute Permit2 approvals (`SC1–SC10`) and client/API idempotency keys. | `positiveFrictionPolicy.ts`, `HoldToConfirmButton` |
| **4. ROSCA / Escrow Defaults & Self-Rescue** | Late-payment slashing, reputation decay, or collateral draws in `TandaPoolVault.sol` | **`[A4]` Attribution-First Griefing Immunity & `72h` Self-Rescue:** Live `TandaBillV2` / `FastTandaBillV2` escrows enforce **zero punitive principal confiscation** and unpausable **`72h refundExpired()`** self-rescue with **zero HBS penalty**. Any rotating `TandaPoolVault.sol` with collateral buffers or slashing mechanics is strictly **Lane-4 `[HUMAN_GATE]`** pending external smart-contract audit and owner authorization. | `TandaBillV2.sol`, `CSOMultiPayerSecurity.t.sol` |
| **5. Productive Reserves & External DeFi Routing** | `YieldEscrowAdapter.sol` routing float to external ERC-4626 / money-market pools | **Solvency & Rehypothecation Air-Gap:** Live `TandaBillV2` split escrows hold **1:1 non-rehypothecated principal** (`ContractAssetBalance >= sum(ClaimablePrincipal)`). Separate `TandaSave.sol` Productive Reserves operate via explicit opt-in ungameable user withdrawal; any external DeFi rehypothecation adapter (`YieldEscrowAdapter.sol`) is **Lane-4 `[HUMAN_GATE]`** pending third-party audit, `> 10,000`-run Foundry fuzzing, and legal/custody sign-off. | `EscrowInvariant.t.sol`, `TandaSave.t.sol`, Lane-4 Gate |
| **6. Session Keys, Cross-Chain Solvers & ZK Pools** | `ERC-7579` recurring auto-debit session keys, `ERC-7683` solvers, `ERC-5564` stealth pools | **Zero-Custody & Two-Tier Protocol Gate:** FluxNimbusAi backend servers NEVER hold private keys or session keys. Autonomous recurring pull-session modules (`ERC-7579`), cross-chain intent solvers (`ERC-7683`), and ZK-shielded pools (`ERC-5564`) are **Lane-4 `[HUMAN_GATE]`** upgrades requiring formal invariant verification prior to mainnet deployment. Live privacy defaults enforce private-by-default participant amounts, scoped World ID nullifiers, and `Cache-Control: no-store` on standing/dossier APIs. | `csoHbsShield.ts`, `guru_mailbox.py` Lane-4 Lock |
| **7. Reconciled TandaNomics (`$TANDA` PoVB)** | Generic micro-rebate token incentives or inflationary emission drips | **Reconciled TandaNomics (`docs/TANDA_POVB_TOKENOMICS_RFC_V1.md`):** Immutable `33,000,000` `$TANDA` supply (`0` `mint()` selector on `TandaToken.sol`; `0%` founder/VC/team pre-mint; `FounderExcluded()` permanent) locked in zero-admin **Container B** (`CREATE2` deterministic **PoVB Minter / Reserve**). **Engine 1 (Genesis PoVB Mining):** Asymptotic decay $E_t = h \cdot M_{t-1}$ ($h \in [1.5\%, 2.0\%]/\text{wk}$); `B1`/`B2` accrue verified TandaHBS history retroactively while live `$TANDA` mining unlocks at **`B3+` (`proven pattern`) + World ID** (`p_clear * fake <= 0.12`); one-time Container B POL draw capped at `<= 660,000` `$TANDA` (`<= 2.0%`). **Engine 2 (Zero-Inflation River Recycling):** Opt-in protocol revenue recycles through 30m + 24h TWAP circuit-breaker execution into the River without minting `1` wei above `33M`. Non-checkout utilities remain strictly bounded (HBA sponsor bonds, optional `B4–B5` stranger credibility bonds, `ERC-8183` oracle bonds, 1–2 epoch pre-snapshot quadratic Kaizen signaling), while `TRAIN-2` mainnet stays **Lane-4 `[HUMAN_GATE]` (`PAUSED`)** until explicit owner GO. | `TANDA_POVB_TOKENOMICS_RFC_V1.md`, `TandaToken.sol`, Lane-4 Gate |

---

## Executive Summary

Designing a peer-to-peer (P2P) financial and split-bill application capable of handling complex multi-party financial logic (itemized splitting, recurring pooled circles/tandas, cross-currency settlement, productive reserves, and proportional share splits) while retaining the intuitive immediacy of top consumer payment apps presents an acute human-computer interaction (HCI) paradox. Complexity typically scales linearly with cognitive friction; however, consumer retention in financial applications demands near-zero cognitive load.

This specification establishes the empirical, scientifically validated psychological, ergonomic, and systems-level fundamentals required to construct a high-retention fintech platform. It translates these behavioral laws into TandaBill's Web3 blockchain architecture on World Chain (`480`)—utilizing Account Abstraction, zero-knowledge personhood attestations, and intent-centric execution—eliminating traditional decentralized UX bottlenecks. Finally, it codifies an executable, deterministic **AI Development Checklist & Engineering Guide** governing autonomous and human-assisted development across the `FluxNimbusAi` TandaBill pipeline.

---

## Part 1: Empirical & Scientific Foundations of High-Retention Financial UX/UI

To achieve habitual weekly usage and effortlessly manage complex financial calculations without inducing user anxiety, application design must adhere to proven cognitive psychology, psychophysics, and behavioral economics principles.

### 1.1 Cognitive Load Theory (Sweller) & Progressive Disclosure

Human working memory is severely constrained, capable of holding roughly $4 \pm 1$ chunks of novel information simultaneously (Cowan, 2001). Cognitive Load Theory distinguishes between three types of load:

- **Intrinsic Load:** The inherent difficulty of the financial task (e.g., splitting a restaurant bill among 7 people with variable tax, tip, and shared appetizers).
- **Extraneous Load:** Friction caused by poor interface presentation (e.g., cluttered tables, raw wallet addresses, raw ledger terminology).
- **Germane Load:** Cognitive effort dedicated to building a lasting mental model of how the system works.

**Application to Split-Bill Architecture (3-Layer Progressive Disclosure):**
To accommodate both novice users (splitting `$20` evenly) and power users (creating multi-seat circles or conditional escrow splits), the UI enforces Progressive Disclosure:

1. **Primary Layer (Novice Default):** Presents only three variables: **Who**, **How Much**, and **What For**. Equal split is pre-selected by default.
2. **Secondary Layer (Contextual Expansion):** Triggered only on intent (tapping `"Customize Split"` or scanning a receipt via OCR), revealing percentages, shares, or itemized tap-to-claim chips without leaving the visual context.
3. **Tertiary Layer (Power/Pro Mode):** Programmable rules, recurring schedules, reserve routing, and multi-sig approvals tucked behind structured natural-language templates (`"If X happens, split Y"`).

### 1.2 Quantitative Laws of Human-Computer Interaction (Psychophysics)

- **Hick-Hyman Law (Decision Latency):**

$$T = b \cdot \log_2(n + 1)$$

  Where $T$ is reaction time, $n$ is the number of equally probable choices, and $b$ is an empirically derived constant. Every additional button on a payment screen logarithmically increases decision paralysis. **Mandate:** Restrict primary action screens to a **single dominant Call-to-Action (CTA)** and a maximum of **3 distinct navigation pathways**.

- **Fitts's Law (Motor Ergonomics):**

$$MT = a + b \cdot \log_2\left(\frac{2D}{W}\right)$$

  Movement time ($MT$) to a target depends on the distance to the target ($D$) and the width of the target ($W$). In mobile financial apps, primary transactional triggers (`"Pay"`, `"Request"`, `"Settle"`, `"Fund Escrow"`) must reside in the natural thumb-arc zone (bottom `35%` of the viewport) with generous touch targets ($\ge 48 \times 48\text{ dp}$) to prevent motor errors during high-stakes monetary confirmation.

- **Doherty Threshold ($< 400\text{ ms}$ System Feedback):**
  Productivity and perceived flow surge when computer response time stays below $400\text{ ms}$. Because on-chain settlement finality takes seconds, the interface must decouple **UI Optimistic State** ($< 100\text{ ms}$ haptic + visual confirmation of intent) from **Asynchronous Finality** (background `UserOperation` / settlement streaming with deterministic recovery).

### 1.3 Behavioral Economics of Social Money

Money transfers between peers carry acute social friction. Splitting bills triggers **Mental Accounting** (Thaler, 1985) and the **Pain of Paying** (Prelec & Loewenstein, 1998)—fMRI studies demonstrate that parting with money activates the insula, the brain region associated with physical and social pain.

- **Asymmetric Loss Aversion (Kahneman & Tversky):** Losses loom roughly $2.25\times$ larger psychologically than equivalent gains:

$$U(x) = \begin{cases} x^\alpha & \text{if } x \ge 0 \\ -\lambda(-x)^\beta & \text{if } x < 0 \end{cases} \quad (\lambda \approx 2.25)$$

  **Design Implication:** Frame settlements around net balance restoration and group harmony rather than aggressive debt collection. Use neutral, system-mediated nudges (`"TandaBill reminder: Settle $24.00 to close Friday Dinner"`) so the requester avoids interpersonal awkwardness ("social tax" elimination).

- **Ethical Habit Loop (Eyal / Fogg Behavior Model $B = MAP$, Reconciled with §0):**
  Behavior ($B$) occurs when Motivation ($M$), Ability ($A$), and a Prompt ($P$) converge simultaneously:
  - **Trigger:** Receipt photo capture, QR/link tap-to-split at the table, or group event reminder.
  - **Action:** Ultra-high Ability (1-tap biometric settlement below `$100`).
  - **Ethical Reward:** Immediate social closure (verified settlement receipts, shared group completion confirmation, and ungameable Proof-of-Contribution standing—strictly zero streaks and zero manipulative dark patterns per `§0`).
  - **Investment:** Building trusted Tanda circles, verified counterparty graphs, and portable TandaHBS standing (`B1–B5`).

---

## Part 2: Non-Product Foundational Pillars for Application Success

### 2.1 Trust Engineering & Perceived Security Architecture

In financial software, zero friction can paradoxically feel unsafe when moving larger sums. Research in **Positive Friction** shows users require calibrated ceremony proportional to transaction risk:

- **Micro-transactions ($< \$100$):** Instant biometric tap; zero confirmation modals.
- **Elevated / Macro-transactions or Programmable Escrows ($\ge \$100$ / $\ge \$500$):** Deliberate **"Hold-to-Confirm"** haptic control ($1.2\text{ s}$ duration) displaying deterministic outcomes (`"Recipient receives exactly $500.00; Fee: $0.00"`).
- **Idempotency & Auditability:** Every action guarantees exact-once execution via deterministic `idempotencyKey` locking, human-readable receipts, and deterministic state recovery if connectivity drops mid-flight.

### 2.2 Network Effects, Viral Coefficient ($K$-Factor), & Cold-Start Mechanics

Split-bill apps live or die by Metcalfe's Law ($V \propto n^2$). New apps fail when all participants in a dinner party must install and complete full onboarding before a single bill can be split.

- **Single-Player Utility & Accountless Guest Settlement:** A single TandaBill user can create a split and share a universal web link / QR code (`/bill/[address]`), allowing BiStander / Guest participants (capped transparently per `B1–B5` Guest safety bands: `$25 / $100 / $300 / $500 / $500`) to inspect their itemized share and settle via World App or external browser wallet (`EIP-6963` / `EIP-1193`) in $< 15\text{ seconds}$, then optionally claim full verified human standing later.

### 2.3 Debt Graph Simplification & Mathematical Integrity

Complex group travel or roommate expenses generate tangled bilateral obligations (Alice owes Bob `$20`, Bob owes Charlie `$20`, Charlie owes Alice `$20`).

- **Min-Cash-Flow Graph Algorithm:** The split engine computes net vertex balances across a directed debt graph $G = (V, E)$ so that $N$ active participants never execute more than $N - 1$ total transfers to reach complete equilibrium ($0$ transfers on balanced cycles), while maintaining cryptographic traceability back to every original receipt ID.
- **Fixed-Point Arithmetic & Remainder Determinism:** IEEE 754 floating-point math is banned for currency. All values are represented in integer atomic units (`BigInt`, $10^6$ for `USDC`, $10^{18}$ for `WLD`), and indivisible atomic units (e.g., `$100.00 / 3`) are allocated via verifiable deterministic round-robin / hash-seeded rotation so no single participant perpetually absorbs rounding remainders.

### 2.4 Regulatory Compliance, Privacy, & Dispute Governance

- **Tiered Progressive Standing (`TandaHBS` + World ID):** Low-value social splitting works immediately within bounded Guest/B1 caps (`$25–$50`), unlocking higher `B2–B5` safety caps (`$250–$15,000`) smoothly through zero-knowledge World ID Proof-of-Humanity and settled net-flow history (plus bounded `ERC-8004` mandates `<= $250` standalone / sponsor-backed caps for AI agents).
- **Social Privacy Defaults:** Financial amounts and wallet standing dossiers default to **Private / Participant-Scoped** (`Cache-Control: no-store`, per-bill scoped World ID nullifiers), preventing public balance surveillance while permitting voluntary shareable proof cards without exposing private net worth.

---

## Part 3: Translating Scientific FinTech Fundamentals to Web3 Blockchain Architecture

Traditional Web3 dApps violate core scientific UX laws: 12-word seed phrases violate Cognitive Load Theory; fluctuating native gas tokens violate Mental Accounting; raw hexadecimal strings (`0x71C...89A`) induce Loss Aversion anxiety; and block confirmation waits break the Doherty Threshold. TandaBill operates blockchain infrastructure as an invisible, verifiable settlement layer (**"Web2.5 UX with Web3 Guarantees"**).

### 3.1 Eradicating Onboarding & Signing Friction via Account Abstraction (`ERC-4337` / `EIP-7702` / World Safe)

- **Passkey & Biometric Smart Accounts:** Eliminate seed phrases on consumer surfaces via device Secure Enclave / World App Safe (`ERC-4337`) and `WebAuthn` (`secp256r1`) smart accounts.
- **Gasless UX via Sponsored Execution:** Users never manage native gas tokens to split a dinner bill on World Chain (`480`); World App MiniKit relayers and `ERC-4337` paymasters abstract gas completely while preserving TandaBill's `$0.00` checkout fee law.
- **Exact-Bound Permit2 & Scoped Session Policies (`§0` Gate):** Live checkout enforces exact-amount, single-bill, 5-minute Permit2 signatures (`SC1–SC10`). Future on-chain `ERC-7579` recurring session-key modules remain gated under **Lane-4 `[HUMAN_GATE]`** with strict max-spend-per-period, whitelisted contract/recipient, and expiry bounds.

### 3.2 Solving Complex Financial Needs Natively with Smart Contracts

- **Non-Custodial Multi-Seat Escrows & Rotating Circles (`TandaBillV2` / `TandaPoolVault.sol`):** Multi-payer bills settle atomically via `TandaBillV2` / `FastTandaBillV2` with unpausable `confirm`, `claim`, and `72h refundExpired()` self-rescue (`[A4]` zero penalty). Future rotating collateralized ROSCAs (`TandaPoolVault.sol`) follow **Lane-4 `[HUMAN_GATE]`** review.
- **Productive Reserves (`TandaSave.sol` & Lane-4 `YieldEscrowAdapter.sol`):** Users can park reserves in `TandaSave.sol` with ungameable depositor withdrawal (no owner lock). External money-market rehypothecation adapters (`YieldEscrowAdapter.sol`) remain strictly behind **Lane-4 `[HUMAN_GATE]`**.
- **Intent-Centric & Multi-Rail Settlement:** Support seamless settlement across World App MiniKit 2.0 and desktop/mobile `EIP-6963` / `EIP-5792` / `EIP-1193` wallets, with cross-chain `ERC-7683` intent solvers gated under **Lane-4 `[HUMAN_GATE]`**.
- **Confidentiality & Human-Readable Identity:** Abstract hexadecimal addresses behind `@username` World handles / ENS subnames and QR handshakes, while protecting counterparty histories through participant-scoped endpoints (and future **Lane-4 `[HUMAN_GATE]`** `ERC-5564` / confidential L2 primitives).

---

## Part 4: The FluxNimbusAi Master Checklist & AI Development Guide for TandaBill

> **AI SYSTEM DIRECTIVE:** Every pull request, UI component, smart contract, and state machine across `tanda` and `tanda-miniapp` MUST pass the validation gates defined below prior to merge.

### 4.1 Core Architectural Commandments (Zero-Violation Rules)

1. **The Invisible-Chain Rule:** No UI screen or unhandled error toast in standard user mode may expose raw Web3 internals (`Gas`, `Gwei`, `Nonce`, `Seed Phrase`, `RPC`, `Smart Contract`, `Revert`, raw RPC URLs, or raw `0x...` hex calldata/hashes). Translate all states into plain human financial semantics.
2. **The 3-Tap / 10-Second Rule:** Creating and dispatching an equal bill split among contacts must require $\le 3$ primary interactions and $< 10\text{ seconds}$ elapsed time.
3. **The $< 400\text{ ms}$ Optimistic State Rule:** Every user interaction must yield visual and haptic confirmation within $100\text{–}400\text{ ms}$. Blockchain `UserOperation` lifecycle bundling executes asynchronously via background state machines with deterministic retry/recovery.
4. **The Integer-Only Monetary Rule:** IEEE 754 floating-point primitives (`float`, `double`, JS `Number` decimal arithmetic) are strictly banned for currency math. Use arbitrary-precision integers (`BigInt` in TypeScript, `int` in Python, `uint256` in Solidity) scaled to atomic token decimals ($10^6$ for `USDC`, $10^{18}$ for `WLD`) paired with deterministic remainder allocation.
5. **The Non-Custodial Safety Rule:** FluxNimbusAi backend servers must never hold unilateral private key custody over user funds. All user vaults, escrows, and reserves operate via `ERC-4337` smart accounts or audited non-custodial contracts where users retain cryptographic exit guarantees (`72h refundExpired()` and ungameable `TandaSave` withdraw).

### 4.2 Phase-by-Phase AI Verification Checklist

#### Module A: Cognitive UX, Ergonomics & Progressive Disclosure
- [x] **Chunking Audit:** Every viewport displays $\le 4$ distinct primary informational clusters.
- [x] **Thumb-Zone Compliance:** Primary transactional CTAs (`"Split Now"`, `"Settle Up"`, `"Fund Escrow"`) reside in the bottom viewport safe area with touch targets $\ge 48 \times 48\text{ dp}$.
- [x] **Progressive Complexity:** Split creation defaults to **Equal Split** on load, tucking Percentage, Shares, Exact Amounts, and Itemized Receipt splits inside contextual secondary drawers.
- [x] **Calibrated Positive Friction:**
  - Transactions $< \$100$ (`< 100_000_000` micro-USDC): Single biometric/passkey tap.
  - Transactions $\ge \$100$ (including macro $\ge \$500$) or multi-seat escrow commitments: Tactile `"Hold-to-Confirm"` ($1.2\text{ s}$) with explicit total outflow and `$0.00` TandaBill fee breakdown.
- [x] **Loss-Aversion Framing:** Settlement reminders use neutral, constructive copy (`"Settle $24.00 to close Taco Tuesday"`) — never aggressive `"OVERDUE DEBT"` shaming.

#### Module B: Social Graph, Cold-Start & Multi-Party Math Engine
- [x] **Accountless Guest Checkout:** Non-registered recipients can open a TandaBill URL/QR, inspect their share, and settle within Guest safety caps without installing World App first.
- [x] **Proportional Tax & Tip Itemization Pipeline:** Receipt itemization distributes tax and tip proportionally to each participant's claimed subtotal in atomic `BigInt` units:

$$\text{Total}_i = \text{Items}_i + \left\lfloor (\text{Tax} + \text{Tip}) \times \frac{\text{Items}_i}{\sum_{j=1}^{n} \text{Items}_j} \right\rfloor + r_i$$

- [x] **Deterministic Penny Allocation:** When integer division leaves remainder $R \in [1, n-1]$ atomic units, distribute $1$ atomic unit to $R$ participants via verifiable deterministic round-robin / hash-seeded rotation so $\sum_{i=1}^{n} \text{Total}_i \equiv \text{Subtotal} + \text{Tax} + \text{Tip}$.
- [x] **Debt Graph Simplification Engine:** Group ledger mode simplifies circular debts across $N$ active participants to at most $N - 1$ net settlement transfers ($0$ transfers on closed cycles) while preserving immutable receipt-ID audit lineage.

#### Module C: Web3 Infrastructure, Account Abstraction & Privacy
- [x] **Smart Account & Multi-Rail Readiness:** Seamless World App Safe (`ERC-4337`) + `EIP-6963` / `EIP-5792` / `EIP-1193` wallet connectivity without seed-phrase prompts.
- [x] **RPC / Relayer Resilience & Sponsored Gas:** Redundant Chain-480 RPC fallback and gasless MiniKit relayer flow with `$0.00` checkout fee honesty.
- [x] **Exact-Bound Approvals & Gated Session Policies:** `SC1–SC10` exact-amount 5-minute single-bill Permit2 bounds live; recurring `ERC-7579` session keys gated under Lane-4 `[HUMAN_GATE]`.
- [x] **Default Confidentiality:** Private-by-default participant amounts, `Cache-Control: no-store` standing headers, and per-bill scoped World ID nullifiers.

#### Module D: Smart Contract Security & Escrow / Reserve Invariants
- [x] **Checks-Effects-Interactions (CEI) & Reentrancy Guards:** Enforced across `TandaBillV2.sol`, `FastTandaBillV2.sol`, and `TandaSave.sol`.
- [x] **Solvency Invariant Testing (Foundry Fuzz & Formal Checks):** Continuously proven across Foundry fuzz suites:

$$\text{ContractAssetBalance} \ge \sum_{u \in \text{Users}} \text{ClaimablePrincipal}_u + \sum_{u \in \text{Users}} \text{ClaimableReserves}_u$$

- [x] **Griefing-Immune Defaults & Emergency Escape Hatch:** Unpausable `confirm`, `claim`, and `72h refundExpired()` self-rescue directly on World Chain (`480`) even if frontend infrastructure is offline.

#### Module E: Ethical Habit Loops & Privacy-Preserving Telemetry
- [x] **Zero-PII Aggregate Funnel Targets:**
  - Time-to-First-Split (`TTFS`): $< 45\text{ seconds}$.
  - Guest-to-Verified Conversion Rate: $> 35\%$.
  - Split Settlement Velocity (`%` settled within `24h`): $> 80\%$.
- [x] **Honest Reserve & Contribution Feedback:** Surface verified settlement proofs and opt-in `TandaSave` reserve balances transparently without banned hype terms and with zero streaks.

### 4.3 Reference Architecture Blueprint for TandaBill (FluxNimbusAi Stack)

| Architectural Layer | Technology & Pattern Specification | Scientific / UX & Security Justification |
| :--- | :--- | :--- |
| **Client Presentation** | Next.js 15 / React 19 (`60–120 fps`), Optimistic UI State + Haptic Engine (`fireHaptic`), `HoldToConfirmButton` (`>= 48px`, `1.2 s`) | Satisfies Doherty Threshold ($< 400\text{ ms}$), Fitts's Law ($\ge 48\text{ dp}$), and calibrated positive friction. |
| **AI & Math Layer** | `intentParser.ts` NL Split Parser, `scientificSplitEngine.ts` (`BigInt` proportional tax/tip + $N-1$ Min-Cash-Flow), `csoHbsShield.ts` | Eliminates Intrinsic & Extraneous Cognitive Load while guaranteeing zero floating-point drift and zero HBS IP extraction. |
| **Identity & Standing** | World ID 4.0 ZK Proof-of-Humanity, `@username` handles, 6-Chain `TandaHBS` (`B1–B5` Human/Guest + `ERC-8004` Agent bounds) | Removes seed-phrase anxiety; maps cryptographic identity to human social memory without pay-to-boost bias. |
| **Account & Execution** | World App MiniKit 2.0 (`ERC-4337` Safe), `EIP-6963` / `EIP-5792` Multi-Rail, Exact-Bound 5-min Permit2 (`SC1–SC10`), Lane-4 `ERC-7579` / `ERC-7683` | Eliminates native gas token friction and unlimited token approvals. |
| **Core Protocol Contracts** | `TandaBillV2.sol` & `FastTandaBillV2.sol` (Multi-payer escrow + `72h` self-rescue), `TandaSave.sol` (Productive Reserves), `TandaToken.sol` / `TandaRiverVault.sol` (Lane-4 `TRAIN-2` paused) | Unlocks non-custodial multi-party settlement and ungameable reserves with `$0.00` checkout fees. |
| **Privacy & Airlocks** | Scoped World ID nullifiers, `no-store` standing headers, `comms_airlock.py` (Zero-LLM inbound sanitizer), `invisibleChainAudit.ts` | Protects users from balance surveillance, prompt injection, and leaked RPC/hex error strings. |

### 4.4 Mandatory 4-Step Pre-Commit Reflection Loop

Whenever an AI engineering agent or human developer within the `FluxNimbusAi` pipeline creates or modifies a TandaBill feature, it MUST execute and pass this 4-Step Pre-Commit Reflection Loop (`scripts/hci_scientific_gate.mjs` + `scripts/ssot_check.py` + `provgate.py`):

1. **Novice vs. Power Test:** *"Can a first-time non-crypto user complete the primary happy path on this screen in one glance ($\le 3$ taps / $< 10\text{ s}$) without reading instructions, while an advanced user can still access custom splits within two taps?"*
2. **Cognitive, Secret & Web3 Leak Scan:** *"Did any blockchain implementation detail (`gas`, `gwei`, `nonce`, `seed phrase`, `revert`, chain IDs, raw `0x` hexes, RPC URLs) or confidential HBS constant leak into the presentation layer or error messages?"*
3. **Edge-Case Financial Determinism Check:** *"What happens if a bill total is not evenly divisible, a participant goes offline mid-split, or a payer needs `72h refundExpired()` self-rescue?"*
4. **Security & Solvency Invariant Check:** *"Are all monetary calculations `BigInt` integer-safe, mutations `idempotencyKey`-locked and CSRF/rate-guarded on the client/API layer, and solvency-proven on the smart contract layer?"*
