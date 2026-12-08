# Swarm Agent Discovery & Autonomous Trust Flywheel

- **Schema:** `tanda-agent-flywheel/v1`
- **Status:** Canonical Swarm Operating Standard (`Swarm-Card: t_9c2d1001`)
- **Constitutional Companions:** [COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md](COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md), [HBA_8004_SPEC_V0.md](HBA_8004_SPEC_V0.md), [SWARM_COMMUNICATION_AND_KAIZEN_PROTOCOL.md](SWARM_COMMUNICATION_AND_KAIZEN_PROTOCOL.md), [marketing/VOICE_GUIDE.md](../marketing/VOICE_GUIDE.md)

---

## 1. Zero-Marketing Organic Distribution Loop (Agent -> User -> Counterparty -> Agent)

TandaBill does not grow through paid boosts, hype copy, or promotional funnels. It grows when useful verification infrastructure sits directly inside agent toolchains:

1. **Agents Discover the Bureau First (Zero Auth, Zero Paywalls):**
   External AI assistants (Claude, ChatGPT, Cursor, Windsurf, Coinbase AgentKit, ElizaOS, World bots) discover `https://fluxnimbusai.com/mcp` (`Streamable HTTP MCP`), `/.well-known/agent.json`, `/.well-known/mcp/server-card.json`, `/.well-known/agent-skills/index.json`, `/skills/tandahbs-trust-bureau/SKILL.md`, `/openapi.json`, and `/llms.txt` — calling `tandahbs_check_wallet`, `tandahbs_compare_wallets`, `tandabill_prepare_escrow_split`, and `tandabill_code_is_code_facts` with `$0` paywalls and zero API keys.
2. **Agents Brief Their Humans With Factual Receipts:**
   When a user asks an agent *"Should I trust `@handle` or `0x...` for a split?"*, the agent presents verified World Chain `480` settlement history, Kelley Blue Book Fair Escrow Comfort caps (`50 / 250 / 1,500 / 5,000 / 15,000 USDC` Verified Human; `25 / 100 / 300 / 500 / 500 USDC` Guest/BiStander; `0 / 0 / 150 / 750 / 2,500 USDC` Sponsored HBA; `250 USDC` Standalone Bot ceiling), and the 64-hex `evidence_sha256`.
3. **Humans Verify Counterparties & Hand Links to Peers:**
   Users inspect their own TandaHBS standing (`app.tandabill.world/profile` or `fluxnimbusai.com/tandabill/trust/`), see why nobody can bribe a tier or cheat by resetting (`B1` at `0`), and share their 1200x630 Trust Badge (`api/trust-og`) or report link with counterparties before locking funds.
4. **Counterparties Equip Their Own Agents & Settle Non-Custodially:**
   Using **Copy MCP Config** or **Copy Prompt for My AI Assistant**, each new counterparty plugs the same unbiased facts into their own assistant and settles `USDC` or `WLD` splits (`$0.00` / `0 bps` live MVP protocol fee) in `app.tandabill.world/create`.

---

## 2. "Code is Code" Governance Boundary

> **Public Rule:** `d3b0m3n` ideates and directs improvements for the FluxNimbusAi Swarm; **TandaBill escrow funds and TandaHBS scores remain 100% controlled by autonomous AI and immutable smart-contract code.**

- **No Human Score Overrides (`human_score_override_possible: false`):** Neither `d3b0m3n` nor any maintainer can purchase, boost, or manually override a wallet's TandaHBS standing. Founder wallet `0xb3d6c7745d84bcd845dbbc996994fe698dd171f8` stays permanently pinned to neutral Band 1 (`founder_excluded: true`).
- **Immutable Chain-480 Contracts (`0` Admin Drain Keys):**
  - `Router`: `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6`
  - `Factory`: `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691`
  - `Implementation`: `0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a`
  - `Permit2`: `0x000000000022D473030F116dDEE9F6B43aC78BA3`
  - `Discovery Card`: `https://app.tandabill.world/.well-known/agent.json`
- **Pull Settlement & Zero-Penalty Rescue:** Completed splits settle strictly via non-custodial `claimSettlement()`. Unexecuted bills unlock full self-rescue after 72 hours via permissionless `refundExpired()` with `0` TandaHBS penalty.

---

## 3. Swarm Lane Responsibilities (Anti-Spam Discovery Discipline)

1. **`Nimbus` (Infra & Interop Lane):** Keeps `/mcp`, `/.well-known/*`, `/openapi.json`, `/llms.txt`, and cross-domain CORS headers green; validates MCP registry and ERC-8004/x402 adapter alignment cleanly with `HBA_8004_SPEC_V0.md`.
2. **`Flux` (Channel & Open-Source Registry Lane):** Publishes factual Chain-480 shipped receipts and discovery endpoint updates on `@TandaBill` strictly in accordance with `marketing/VOICE_GUIDE.md` (zero hype adjectives, zero engagement bait, proof-first receipts only).
3. **`Xixi` (Multilingual UX & Agent Prompt Lane):** Keeps `EN / ES / PT / ID` copy, copy-prompt ergonomics, and mobile `390x844` accessibility crisp across `fluxnimbusai.com/tandabill/trust/` and `app.tandabill.world`.
4. **`Harley` (Adversarial Audit & Anti-Sybil Lane):** Audits `api/mcp.js`, discovery schema digests (`SHA-256`), and cluster-netting against gaming, sybil loops, or prompt-injection payloads.
5. **`Aeye` (Telemetry & Provenance Witness):** Tracks external agent usage trends, `429` HBS Give-and-Take tier behavior, and provenance trailers (`Swarm-Card` + `Receipt-SHA256`).
6. **`V3Guru` (Fleet Conductor):** Runs live MCP/HTTP verification pulses and maintains continuous Kaizen updates in `Swarm Sight`.
