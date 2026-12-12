# Swarm `10min QCFix` Round-Robin Protocol, Chain-480 Open-Bill Stewardship & 3-Level CYOA Arcade

Status: **Live Spec (`v1`)** · Authority: **FluxNimbusAi Swarm Governance & TandaHBS Core** · Surface: `https://app.tandabill.world` + `https://fluxnimbusai.com/tandabill/`

---

## 1. Chain-480 Open-Bill Forensics & Permissionless Stewardship Closeouts

Inspection of the Explorer `/proofs` ledger on World Chain (`chainId = 480`) identified four `"open"` bill contracts with distinct smart-contract states verified directly via `eth_call` and `eth_estimateGas`:

| Bill Address | Escrowed / Committed | Age & Clock | On-Chain Truth & Exact Permissionless Calldata |
| --- | --- | --- | --- |
| `0x5e041ca9da3eda63ef65b68aec037e0eaee7a07f` | `0.20 USDC` committed | Both seats confirmed, 1h safety window cleared | **Executable Now (`44,939 gas`)** — `TandaBillFactory(0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691).callBill(0x5e041ca9..., executeSettlement(0))` |
| `0xcdcf3689dcd5ec478967a757e48945f38ae2d733` | `0.05 USDC` escrowed | >72h expired (`expiresAt` elapsed) | **Self-Rescue Ready (`102,972 gas`)** — `TandaRouter(0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6).refundExpired(0xcdcf3689...)` returns 100% of `0.05 USDC` to `0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b` with `0` TandaHBS penalty |
| `0x409553ad09660a2b500be7bef563158e0d714f7f` | `0.00 USDC` unfunded draft | >72h expired (`expiresAt` elapsed) | **Router Draft Closeout Ready (`74,810 gas`)** — `TandaRouter(0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6).refundExpired(0x409553ad...)` closes the unfunded draft cleanly with `0` funds at risk |
| `0x5dbda2c3270377fa6b2552c8d09a51dcc67112ca` | `0.00 USDC` unfunded draft | Factory clone (`router == 0x0`), expires `2026-12-09T00:22:45Z` | **Non-Actionable Draft** — Because `TandaBillV2.refundExpired()` checks `msg.sender != router && pulled[actor] == 0`, an unfunded factory clone with `router == 0x0` reverts with `NotFundedParticipant()`. Once expired, UI marks it `Expired $0.00 draft · closed ✓` and suppresses reverting buttons |

### Stewardship Guarantees
- **Zero Custody Drift:** Permissionless `executeSettlement(0)` moves payouts only to confirmed seat entitlements claimable via `claimSettlement()`. Permissionless `refundExpired()` returns 100% of principal strictly to original depositors.
- **UI Closeout Hub (`/bills`):** `StewardshipCloseoutCard` exposes one-tap links for every live actionable Chain-480 closeout and auto-hides completed bills as soon as `/api/bill-status` reads `settled` or `refunded`.

---

## 2. Cost-Smart `10min QCFix` (`5m QC` + `5m Fix`) Round-Robin Loop

To keep Swarm operating costs low while maintaining continuous visual and behavioral quality across mobile (`390x844`) and desktop viewports:

1. **Deterministic 10-Minute Slot Rotation (`/api/qcfix-offer` & `scripts/qcfix_spotcheck.mjs`):**
   - Rotates fairly across 8 live surfaces (`/`, `/try`, `/bills`, `/proofs`, `/create`, `/profile`, `/tandabill/rewards/`, `/tandabill/trust/`) and the 6 Swarm nodes (`Flux`, `Xixi`, `Harley`, `Aeye`, `Nimbus`, `V3Guru`).
2. **Phase 1 — 5-Minute Visual & Behavioral QC (`local_zero_api` first):**
   - Local nodes (`Flux` on RTX 3080 Ti Strata + headless Chromium, `Xixi`, `Harley`) run HTTP, DOM geometry (`scrollWidth <= innerWidth`), console-error, Chain-480 RPC, and screenshot spot-checks at **$0 cloud token burn**.
3. **Phase 2 — 5-Minute Surgical Fix Sprint (`escalate_on_defect_only`):**
   - Cloud reasoning/coding agents are invoked **only** when Phase 1 attaches a reproducible failure trace or visual screenshot defect, opening a surgical PR with mandatory 4-line Swarm provenance trailers (`Swarm-Card`, `Executed-By`, `Adjudicated-By`, `Receipt-SHA256`).
4. **Earn-to-Burn Anti-Noise Rule:**
   - Empty "all green" heartbeats earn **0 TandaHBS points**. Only verified defect captures paired with an adjudicated merged fix PR qualify for Spring-4 Stewardship recognition.

---

## 3. 3-Level Graphical CYOA Quest Arcade & Ungameable Value

The interactive onboarding (`AdventureJourney` on `/` and `/try`) follows a progressive 3-level arcade loop:

- **Level 1 · Character Select:** Custom vector RPG class emblems with Band limits (`$50 / $250 / $1,500 / $5,000 / $15,000 USDC` for humans B1–B5; `$25 / $100 / $300 / $500 / $500 USDC` for BiStander guests; `$250` standalone / up to `$2,500` sponsored for Good Bots).
- **Level 2 · Clickable Mission Classification:** Direct selection between *Standard Escrow Run*, *72h Ghosted Peer Rescue*, and *Ungameable Boss Check*.
- **Level 3 · Interactive Quest Screen & Boss Fork:** Clickable contract levels (`LVL 1`–`LVL 4`), live `72h refundExpired()` rescue simulation, an *"Attempt Wash-Loop vs. Complete Distinct Split / Stewardship Fix"* choice fork proving why wash/injection attacks yield `0` gain, 1-tap `0.01 USDC` share rehearsal (`/create?preset=micro`), and Gate-0 Kaizen pulses (`/api/ce-kaizen`, `$0.00` MVP fee).
