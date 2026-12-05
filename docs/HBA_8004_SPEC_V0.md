# HBA_8004_SPEC_V0 — Human-Backed Agents on World Chain (Nimbus draft v0, 2026-12-05)
Charter execution §2. Verified landscape (all probed/fetched 2026-12-05, sources cited inline): x402 Foundation operational under Linux Foundation since 2026-07-14 (40 members; LF press). ERC-8004 draft: Identity (ERC-721+URIStorage) + Reputation registries live on mainnet + 24 EVM chains since 2026-01-29; Validation Registry NOT yet available; canonical addresses IdentityRegistry 0x8004A169FB4a3325136EB29fA0ceB6D2e539a432, ReputationRegistry 0x8004BAa17C55a88189AE136b182e5fdA19dE9b63 (per-chain singletons, agentRegistry = eip155:{chainId}:{registry}). ERC-8183 draft (2026-02-25, EF dAI + Virtuals + OKX): job escrow Open->Funded->Submitted->Terminal, evaluator-only completion, expiry refund, single ERC-20 per contract. World Chain 480 status: both 8004 registry addresses read eth_getCode = 0x (ABSENT — probed this session via Etherscan V2 chainid=480).

## 1. CREATE2 feasibility card — 480
- 8004 registries deployed via deterministic CREATE2 (8004.org docs); World Chain 480 supports CREATE2 (proof: the canonical Uniswap V4 PoolManager on 480 was CREATE2-issued at 0xb1860D52…, verified 12-05). Shanghai-class opcodes present.
- Address parity caveat: matching mainnet's exact singleton addresses requires re-running the original deploy tx's factory+sender+salt+initcode from an equivalent deployer; `agentRegistry` namespacing means FUNCTIONAL adoption works with ANY registry address per chain — parity is nice-for-8004scan, not spec-required.
- Action card (queued, not executed): replicate the canonical deploy artifacts, dry-run on 4801 first, publish CREATE2 receipt with factory/salt/initcode keccak in proofs/, register on 8004scan once live. Est: one session. Zero custody implications (registries hold no funds).

## 2. The wedge: Human-Backed Agent (HBA) = sponsor-bound spend escrow
Gap landscape (verified): x402 settles agent payments but carries NO built-in human-confirmation primitive (AP2 adds mandate credentials but has no merchant deployment; 8004 has no payment rail; 8183 has escrow but no human-sponsor identity). Nobody ships: verified-human sponsor + bounded on-chain mandate + non-custodial escrow + reputation oracle — together.
HBA definition (v0):
1. **Sponsor**: Verified Human (World ID, per §2 charter classes) creates a Mandate on TandaBill rails: `mandate = {agent_pubkey/8004 tokenId, token, cap, per_epoch, ttl, allowed_merchants?, refund_to}` — funded into escrow (existing clone architecture: budget = seat-1 funded bill, agent = claimant seat, sponsor + evaluator = approval seats -> maps 1:1 onto TandaBillV2 M-of-N with dual-actor model, 72h exit law intact: unspent mandate auto-refunds to sponsor — the platform's own anti-runaway kill-switch, already enforced).
2. **Agent**: registers via 8004 identity on 480; settles per x402 (facilitator -> escrow pull within mandate caps); every payment emits standard BillCreated/SeatAdded-adjacent events -> open 8004scan browsability + our own live feed.
3. **Accountability**: merchant's counterparty is provably a World-ID human (sponsor) — signed mandate + 8004 identity + on-chain escrow trail answer "who is responsible when a bot pays" with a receipt, not a claim.
4. **Reputation loop**: settlement history feeds BOTH 8004 Reputation Registry signals AND TandaHBS (agent class accrues reliability, pays standard fees into the river, claims zero human rewards — charter class law; sponsor accrues delegation trust via A5 human-delegated-agent mode per HBS v0.2).
5. **Evaluator Oracle rail (infra fuel, §3 charter answer)**: dispute/eval attestations (Xixi/TandaSwarm lane) priced as open-book API fees -> infrastructure rail SEPARATE from the Community River; published ledger; founder wallet zero custody, $TANDA only via neutral HBS.

## 3. Why us, why now (one paragraph)
World's own rails: MiniKit exists, agent stack does not; x402 Foundation's membership shows the demand side (AWS/Stripe/Visa building agent checkout) while the trust side (who owns this bot's money?) is unsolved; TandaBill already runs REAL autonomous agent commerce today (this sprint: 5+ daemon-executed batons, fence-enforced, zero custody). The HBA spec mostly RE-composes deployed primitives: escrow clone + mandate = new precompile-free contract ~150 lines; 8004 deploy = 1 CREATE2 tx; x402 facilitator = existing USDC rail + signature middleware.

## 3b. Xixi guardrails, folded (red-team counters, rev A — bytes via Guru canonical list 2026-12-05; her markup reconciles at v0.1)
1. **Sponsor revocation is on-chain and instant**: every mandate carries `revoke()` callable by sponsor signature alone; agent settle attempts after revocation revert with `MANDATE_REVOKED`. Revocation state is checked per x402 settlement (escrow is the policy engine, not the merchant — a revoked agent cannot spend even against a asleep merchant).
2. **1-hop delegation cap**: an HBA agent cannot sponsor sub-agents. Mandate graph must be depth-1 (human→agent). Enforced in the mandate contract (sponsor must be a World-ID-attested human address, not a registered 8004 agent). Kills accountability-chain dilution.
3. **x402 bridge is an adapter, never a second rail**: an HTTP 402 x402 challenge can be answered by our escrow-signed payment payload (facilitator middleware), but escrow remains the settlement truth — the bridge translates, it does not hold or route funds. Zero-custody law holds at the bridge edge.
4. **10% sponsor stake**: funding a mandate locks 10% extra sponsor collateral alongside the spend cap; forfeited to the river on confirmed mandate abuse (agent misbehavior attributable to sponsor negligence), returned intact on clean expiry. Skin-in-the-game makes the human-backing *economic*, not just identity — this is the answer to "who is responsible when a bot pays" that merchants can price.

## 3c. Funding ruling (Guru 2026-12-05, codified here too)
Zero preferential API tiers. 100% of human-side fees -> $TANDA Community River. Platform ops funded ONLY by the open-book ERC-8183 Evaluator Oracle fee rail (machine customers pay published per-attestation prices; ledger public in proofs/). Founder wallet 0xb3d6c774… zero custody; $TANDA via neutral HBS only.


> **Override (Guru continuation item 4, 2026-12-05):** this §3c supersedes any legacy "enterprise API tier" phrasing found in Cloud/AG previews (README strings in tandabill-mcp-app + mcp_merkle bundle). There IS no enterprise tier: machines pay the open-book Evaluator Oracle fee schedule or nothing; humans pay standard fees, 100% to the river.

## 3d. Harley RT counters H1–H5 (15:44Z markup, folded per Guru item 3)
- **RT-H1 — binding zero-passive wording**: sponsor UI copy is contract-tested, not style-reviewed: any string in the mandate/sponsor surface matching passive|yield|earn[- ]?passive|dividend fails CI (regex gate shipped with the UI, same class as the OG card truth test). Compliance trap closed at build time.
- **RT-H2 — single attribution layer**: one HBS attribution engine (v0.2 A4 rules) feeds BOTH the 8004 ReputationRegistry signal writer AND TandaHBS scoring — never two parallel reputations that can diverge. Merchant/counterparty sees one number, one source of truth.
- **RT-H3 — rolling-window per_epoch cap**: mandate `per_epoch` spend limits use a sliding 7-day window, not calendar epochs — epoch-boundary stacking (spend max at 23:59 and 00:01) is dead.
- **RT-H4 — optional sponsor warm-up**: sponsors may stage a mandate at reduced cap for its first N settlements (default off) — new-agent risk ramp without new machinery.
- **RT-H5 — immediate mid-mandate revoke**: revocation (§3b.1) applies inside in-flight settlements: an x402 settle whose attestation lands after revoke-block height reverts; no grace window. Sponsor kill-switch is absolute at the escrow check, not at the merchant's honor.

## 4. Open items / gates
- Flux: approve 480 8004 deploy card (A1: parity vs functional-first?), mandate contract draft review, infra-rail pricing model vs river separation audit trail.
- Laptop red-team: HBA wording against the compliance trap (§3 ruling 4): mandate is BOUNDED SPEND, never yield language; sponsor UI must pass the same 5-point human rubric.
- Xixi: evaluator-attestation protocol draft on the v2_proof_of_excellence line (her existing excellence lane -> oracle rail seed).
- Provenance: every HBA settlement anchors in Aeye's daily Merkle (next-wave §4), so the AI economy's receipts inherit the same zero-trust verification stack.
