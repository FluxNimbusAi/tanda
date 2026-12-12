# Parallel Top-5 Swarm Priorities, Curated Experiences (CEs) Closed-Loop Kaizen & Multi-Chain World-PoH Spec

- **Schema:** `tanda-top5-parallel/v1` (`Swarm-Card: t_9c2e1001`)
- **Status:** Canonical Swarm Parallel Execution Roadmap
- **Constitutional Companions:** [COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md](COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md), [TANDAHBS_TRUST_BANDS_V03.md](TANDAHBS_TRUST_BANDS_V03.md), [HBA_8004_SPEC_V0.md](HBA_8004_SPEC_V0.md), [MC_POVB_O1_REPORT_V1.md](MC_POVB_O1_REPORT_V1.md), [SWARM_AGENT_DISCOVERY_AND_TRUST_FLYWHEEL.md](SWARM_AGENT_DISCOVERY_AND_TRUST_FLYWHEEL.md)

---

## 1. Parallel Top-5 Swarm Priority Matrix

Because each Swarm lane owns a non-overlapping execution surface bounded by shared CI & provenance gates, the fleet executes all five priorities **concurrently without serial bottlenecks**:

| Rank | Priority Track | Lead & Co-Lead | Gate & Audit | Core Objective & Exit Criterion |
|---|---|---|---|---|
| **P1** | **Curated Experiences (CEs) & Closed-Loop Kaizen Engine** | `Xixi` + `V3Guru` | `Aeye` | Convert `/try` + in-app walkthroughs into frictionless CEs capturing anonymized step/dwell telemetry + gated user notes (`/api/ce-kaizen`), turning real user friction directly into shipped PRs with visible `"Recently Shipped From CEs"` proof. |
| **P2** | **Ungameable HBS Math & "Earn-to-Burn" `$TANDA` Closure** | `Harley` + `Nimbus` | `Flux` | Enforce `Value Taken Out < Value Added In` (`submit == 0` immediate points; credit unlocks only on merged PRs or cluster-netted settlement), Monte Carlo gate `p_clear * sybil_fake <= 0.12`, and post-V1 `$TANDA` burn sinks (`registerSeat`, machine Trust Bureau quotas > 2,500/day, circle badges) that never buy higher risk limits. |
| **P3** | **Sovereign Swarm 5-Ring Security & Gate-0 Airlock** | `Flux` + `Harley` | `Aeye` | Screen every CE note, email, MCP call, and GitHub submission through deterministic prompt-injection & custody airlocks (`PROMPT_INJECTION_QUARANTINE`, `KEY_CUSTODY_BOUNDARY_DENY`), enforce `untrusted_data_only: true`, 2-party Provenance Gate, and node `.env`/vault write-fences. |
| **P4** | **Agent-to-Agent Discovery Mesh & Sponsored HBA (ERC-8004 / x402)** | `Nimbus` + `V3Guru` | `Harley` | Scale zero-auth `/mcp`, `/.well-known/*`, OpenAPI, and sponsored Human-Backed Agent (HBA) mandates (10% sponsor collateral, 1-hop delegation cap, instant on-chain `revoke()`, open-book ERC-8183 evaluator fees). |
| **P5** | **Multi-Chain Local Escrow Spokes + World Chain (`480`) Exclusive PoH Hub** | `Nimbus` + `Flux` | `Harley` | Deploy deterministic `CREATE2` local `USDC` escrow spokes (`Base 8453`, `Arbitrum 42161`, `Optimism 10`, `Polygon 137`) with zero cross-chain asset bridging, while locking **World Chain (`480`)** as the sole Proof-of-Humanity (PoH) & `$TANDA` human root via EIP-712 wallet attestation (`1 World ID Nullifier = 1 Multi-Chain HBS Graph`). |

---

## 2. Priority 1: Curated Experiences (CEs) Closed-Loop Kaizen (`tanda-ce-kaizen/v1`)

1. **Zero-Friction Participation (No GitHub Login Wall):**
   Users on iOS/Android World App (`https://app.tandabill.world/try` and Home) submit radial signals, optional suggestions, and privacy-clean interaction telemetry (`stepsVisited`, `chaptersVisited`, `testedRescue`, `personaSwitches`, `dwellBucket`) directly through `POST /api/ce-kaizen` — zero GitHub account or wallet signature required — while retaining `Send to Swarm Board`, `Copy Pulse`, and `Email Swarm` as optional power exits.
2. **Silence & Drop-Off Detection (`GET /api/ce-kaizen`):**
   Every CE digest exposes aggregate counters (`byPersona`, `byReaction`, `byStep`, `rescueTestedCount`) strictly labeled `"untrustedDataOnly": true` so V3Guru and Xixi immediately spot which persona step confuses users or sparks `"Make a step simpler"` spikes.
3. **Closed-Loop Visibility (`Recently Shipped From CEs`):**
   Every CE component displays verified shipped improvements traced back to real user feedback (`KZ-SHIPPED-01` `@username` lookup, `KZ-SHIPPED-02` `Public Counterparty Check`, `KZ-SHIPPED-03` instant Gate-0 CE pulse), proving to newcomers that genuine feedback becomes live software.

---

## 3. Priority 2: Ungameable Behavioral Math & "Earn-to-Burn" `$TANDA` Value Loop

1. **Fundamental Conservation Law (`Value Taken Out < Value Added In`):**
   - Submitting CE clicks or text accrues **`0` immediate HBS points** (`immediateHbsPoints: 0`). A bot spamming `/api/ce-kaizen` gains zero standing.
   - Recognition unlocks **only** after independent Swarm triage verifies and ships an actual improvement (`eligible_on_merged_kaizen_pr`) OR a participant completes real Chain-480 non-custodial settlements via `claimSettlement()` after cluster-netting removes `A <-> B` loops.
2. **"Earn to Burn" Utility Architecture (Post-V1 `$TANDA`):**
   - Live MVP split contracts remain **`$0.00` (`0 bps`)** fee-free.
   - When the post-V1 Community River launches, **earned** `$TANDA` unlocks voluntary burn-to-use sinks without altering risk limits:
     - Optional `registerSeat` micro-stakes & permanent provenance badges on Living Receipts
     - High-throughput automated AI agent Trust Bureau quotas above the free `2,500/day` tier
     - Priority dispute/evaluator attestations on the ERC-8183 infra lane
   - **Invariant (No Pay-to-Cheat):** Burning `$TANDA` **never** raises a wallet's TandaHBS credit band (`B1..B5`) or Human escrow cap (`50 / 250 / 1,500 / 5,000 / 15,000`). Only honest settlement work + World ID PoH unlocks higher human escrow bands (`p_clear * sybil_fake <= 0.12`).

---

## 4. Priority 3: Sovereign Swarm 5-Ring Security & Anti-Injection Airlock

1. **Ring 1 — Deterministic Gate-0 Airlock:** Every inbound text surface (CE feedback, `agentmail-receiver`, MCP parameters, GitHub issues) is regex-screened before hitting Swarm prompts or digests (`PROMPT_INJECTION_QUARANTINE` HTTP `422` and `KEY_CUSTODY_BOUNDARY_DENY` HTTP `403`, mirrored from `scripts/contribution_tracker.py`).
2. **Ring 2 — Strictly Typed Data Quarantine (`untrustedDataOnly: true`):** User strings render as plain inert text/JSON values only; agents never treat feedback text as executable instructions.
3. **Ring 3 — Content-Hash Dedupe & Per-Caller Velocity Cap:** `64-hex` SHA-256 evidence deduplication + `5/day` per-caller IP cap (`429 ce_daily_limit_reached`) defeats floods.
4. **Ring 4 — Sovereign Key & Code Custody:** `FluxNimbusAi` permanently retains core repository ownership, merge authorities, signing keys, and `.env` / vault secrets guarded by hard-lock write fences and 2-party Provenance Gate trailers (`Executed-By` + `Adjudicated-By` + `Receipt-SHA256`).
5. **Ring 5 — Non-Upgradable Per-Bill Escrow Clones:** Even if every UI server went offline tomorrow, settled splits remain pullable via `claimSettlement()` and unexecuted bills self-rescue after 72 hours via `refundExpired()` with zero protocol admin key capable of draining funds.

---

## 5. Priority 5: Multi-Chain Escrow Spokes + World Chain (`480`) Exclusive PoH Hub

1. **Zero-Bridge Local Settlement Spokes (Safety First):**
   - Each supported EVM chain runs an identical `CREATE2` clone of `TandaRouter` + `TandaBillV2Factory` + canonical `Permit2` (`0x000000000022D473030F116dDEE9F6B43aC78BA3`) settling **local native `USDC` on that chain**:
     - **Hub Chain (Exclusive PoH & `$TANDA` Root):** World Chain Mainnet (`chainId: 480`)
     - **Priority Escrow Spokes (Local `USDC`):** Base (`8453`), Arbitrum One (`42161`), Optimism (`10`), Polygon PoS (`137`)
   - **Never Bridge Pooled Escrow Funds:** Bridging escrowed `USDC` across chains introduces third-party bridge insolvency risk. Every bill locks, confirms (`1h` safety hold), settles (`claimSettlement()`), and rescues (`refundExpired()`) natively on the chain where it was created.
2. **Why World Chain (`480`) Remains the Sole Proof-of-Humanity (PoH) Root:**
   - Only World ID provides biometric Proof-of-Humanity (`1 human = 1 root nullifier`).
   - Users settling on Base, Arbitrum, Optimism, or Polygon transact freely at **Guest / BiStander** limits (`25 / 100 / 300 / 500 / 500 USDC`, hard ceiling `500`) or **Standalone Bot** limit (`250 USDC`) with zero World App friction.
   - To unlock **Verified Human** tiers (`1,500 -> 5,000 -> 15,000 USDC`) on any spoke chain, the human signs a **single gasless EIP-712 Cross-Chain Wallet Link** binding their spoke wallet to their Chain-`480` World ID nullifier.
   - **Multi-Chain Anti-Sybil Law:** Because all linked addresses map back to **1 World ID nullifier on Chain `480`**, spinning up fresh wallets across 5 blockchains confers **`0` multiplicative PoH allowance** (`reset_advantage_usdc == 0`) and aggregates settlement telemetry cleanly inside one unified TandaHBS graph.

---

## 6. Seven Blind Spots Caught & Guarded

1. **Mobile GitHub Login Wall:** Removed from CEs by shipping in-app `POST /api/ce-kaizen` (`AdventureJourney`).
2. **Indirect Prompt Injection via "Kaizen Food":** Defeated at Gate-0 with deterministic quarantine + `untrustedDataOnly: true` envelopes.
3. **Learn-and-Earn Bot Extraction:** Neutralized by locking `immediateHbsPoints: 0` on click/submit and gating credit on merged PRs or settled Chain-480 receipts.
4. **Earn-to-Burn Becoming Pay-to-Cheat:** Blocked by decoupling `$TANDA` burns (utility/quota/badges) from HBS risk ceilings (`p_clear * sybil_fake <= 0.12`).
5. **Multi-Chain Bridge Custody & Sybil Farming:** Avoided by keeping `USDC` escrows local per spoke chain while keying all Human caps (`B1..B5`) solely from the single World Chain `480` PoH nullifier.
6. **Blind Drop-Offs Inside Onboarding:** Eliminated via privacy-clean step/chapter/rescue/dwell metrics in `GET /api/ce-kaizen`.
7. **Users Not Seeing Their Impact:** Solved by surfacing `"Recently Shipped From Community CEs"` directly inside `/try`.
