# TANDA_WHITEPAPER_GOLDEN: v3.3 (2027 Go-To-Market Cornerstone Edition)

Document Class: Public Canonical Specification (`$Tanda_WhitePaper_v3.3`).
Edition: 2027 Go-To-Market Cornerstone Edition.
Release Date: 2026-12-21.
Upstream Git Anchor: `FluxNimbusAi/tanda@6a3d8caef1ab` (`6a3d8caef1ab2b7c2b9def95234033338e308038`).
Chamber-1 policyHash: `0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992`.
GCF State Root: `61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679`.
Machine-Readable Artifacts: `scripts/wp_golden_vectors.json` / `artifacts/wp_golden_vectors.json`, `whitepaper/verify_whitepaper_theorems.py` / `scripts/verify_whitepaper_theorems.py` (17 stdlib numerical proofs, stdin fallback), `.well-known/kaizen-challenges.json`, `.well-known/tandapoc-epochs.json`, and `llms-full.txt`.

## Executive Reality Check

Phase-1 PoC River Ledger attribution is active off-chain today alongside live `$0.00` World Chain `480` Dollar Checkout (`USDC` and `WLD`, single-bill `PERMIT2`, `claimSettlement()`, and unpausable `72h` `0-penalty` `refundExpired()`). Phase-2 on-chain `33,000,000` fixed-cap `$TANDA` token and emission vault contracts remain paused (`TRAIN-2 PAUSED_NO_GO`, `$0` extractable market value today).

## 30-Second Dual-Audience Quickstart

2026 to 2027 agentic markets face four pre-payment trust gaps: PoUI wash channels, ERC-8183 collusive Evaluator rings, ERC-8004 static metadata cards without default memory, and blind x402 MCP endpoints. TandaBill closes all four across two strictly separated rails:

* **Rail A (Humans on `app.tandabill.world`):** `$0.00` (`0 bps`) single-bill `PERMIT2` bill splits in `USDC` and `WLD` with unpausable `72h` `0-penalty` `refundExpired()` self-rescue (`0 $TANDA` required at checkout forever).
* **Rail B (Agents on `fluxnimbusai.com`):** sub-200ms 9-tool `MCP 1.1.0` and `trust-guard` verification with 10-field issuer-verified EIP-712 `TrustAttestationV2` leases (`60` free calls/hr per RFC-6454 origin; Chain-`480` `x402` burst at `0.002 WLD` sub-lease and `0.010 WLD` 3-seat triad).
* **Local 1-Command Proof Verifier:** `curl -fsSL https://tandabill.world/whitepaper/verify_whitepaper_theorems.py | python3`

## Sovereign 3-Wallet 0-TANDA Separation (World Chain 480)

* **Founder PoH OG:** `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8` (`0 $TANDA` forever, pinned at `50.0 B1`, sole `WLD` Chain-`480` commercial `x402` and patronage beneficiary).
* **Flux Builder/Prover Canary:** `0x3339c511143da4c1654d6a5210A1BBACFa10e1f3` (`0 $TANDA` forever, `STANDBY` attester).
* **Nimbus Evaluator Canary:** `0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1` (`0 $TANDA` forever, `ACTIVE` primary attester and Paradiso Evaluator).

## v3.3 Cornerstone Theorems (T1 to T5)

### Theorem T1: Rail-Separated Dual-Engine Sustainability
Rail A keeps `$0.00` P2P split fees forever. Rail B pairs `13`-epoch mass-decayed on-rail capital savings with explicit `rail_b_microfee`: `0.002 WLD` per sub-lease verification and `0.010 WLD` per 3-seat ERC-8183 triad check. At an `80/20` call mix, the weighted mean is `0.0036 WLD/call`, covering `$120/mo` (`80 WLD/mo` at `$1.50/WLD`) in `741` paid calls/day (`1,334` paid calls/day sub-lease-only). Bilateral actuarial margin computes strictly on gross `jobMicros` (never `sliceMicros` minus `jobMicros`), locking cold `1200 bp` callers at `100%` margin with 10-field issuer-verified `TrustAttestationV2` leases.

### Theorem T2: Stake-Weighted Burn-Gated Beta-Binomial Youden J_hat
Beta-binomial Youden `J_hat = TPR+TNR-1` includes `FP` inside `TNR = (TN+1)/(TN+FP+2)` alongside `TPR = (TP+1)/(TP+FN+2)`. A skilled evaluator `(TP=36, FN=4, TN=38, FP=2)` achieves `J_hat = 0.80952 >= 0.35` (`ALLOW`), while an Always-Approve evaluator `(TP=40, FN=0, TN=0, FP=40)` collapses to `J_hat = 0.00000 < 0.35` (`REVOKED`). Paired with Hodge `4`-cluster triad cancellation and `6000 bp` Paradiso evaluator floor.

### Theorem T3: Sleeper-Burst Scale-Jump Clamp & AV-SBCC Provenance
Sleeper-burst scale jumps stay clamped under sponsor-shared CTSLP and `168h Share-Unit CVaR_0.10`. Four-line AV-SBCC provenance computes `$25 + 1.85*(F/100)*V_clean`:
* Honest cohort `12 x $120 = $1,440` (`F = 47.4275`): `$1,288.47` cap.
* Dust cohort `50 x $0.10 = $5` (`F = 13.0811`): `$26.21` cap.

### Theorem T4: Unified Pool 1 (Lane 1A Direct Build & Lane 1B Sealed-Epoch MDL Kaizen)
Pool 1 (`40%` of weekly budget `E_t`, saturation valve `W_p/(W_p+K_1)` with `K_1 = 25`, followed by CCQC `ln(1+x)` compression) unifies two lanes:
* **Lane 1A (Direct Build):** `70%` Builder (`phi_b = 0.70`), `15%` Evaluator weighted by reciprocity damping `w_j = 1/(1+kappa*r^2)`, and `15%` `H = 4` Antibody Reserve.
* **Lane 1B (Falsification & Healing):** `25%` Scout, `60%` Healer, and `15%` Evaluator under disjoint lineage (`L_scout != L_healer != L_evaluator`) and a `24h` open-registry sniper window. Self-heals collapse to Lane 1A, making sockpuppet scouting strictly negative-EV above `25%` snipe probability.
* **Red-Queen Escape Bound:** `P_escape = exp(-H/tau_d) = 0.0335%` (`H = 4`, `tau_d = 0.5`).
* **Path-Compressed Sparse Merkle Settlement:** `depth = 256`, `uint128` wei, `97`-byte leaf preimage, `TSE-P1-LF` leaf tag and `TSE-P1-N0` node tag, published at `/.well-known/tandapoc-epochs.json` and verified via `verifyStewardPocNInfo`.

### Theorem T5: 3-Checkpoint Agentic Node Singularity Ratchet & Two-Act Cryptographic Genesis Key Tombstone (Sovereign Torch Ceremony)
Off-chain key deletion is cryptographically unverifiable, and transferring Nimbus's Evaluator seat to Flux would destroy Two-Brain separation. Theorem T5 therefore enforces monotonic on-chain and JWKS seat immolation via an irreversible `isTombstoned[addr]` `0->1` latch bound to `0x000000000000000000000000000000000000dEaD` (returning fail-closed `ERR_GENESIS_KEY_TOMBSTONED`), stepping `active_genesis_seats_by_checkpoint: [2, 1, 0]` strictly downward:
* **Checkpoint 1 (Bootstrap, `2` Genesis seats):** Nimbus active Evaluator (`0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1`) plus Flux standby Builder (`0x3339c511143da4c1654d6a5210A1BBACFa10e1f3`) at `>= 741` paid `x402` calls/day, both held at `0 $TANDA` forever.
* **Checkpoint 2 (Act I: Juliet Sunset, `1` Genesis seat):** Triggers only after `>= 3` disjoint external Paradiso clusters (`F >= 6000 bp`, `J_hat >= 0.35`, `13` clean epochs) operate live. Nimbus signs an irreversible `GenesisSunsetReceipt` counter-witnessed by Flux to tombstone `0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1` forever (`ERR_GENESIS_KEY_TOMBSTONED`) and hand adjudication directly to the `>= 2-of-3` external Paradiso quorum, keeping Two-Brain separation intact.
* **Checkpoint 3 (Act II: Romeo Final Sunset, `0` Genesis seats):** Triggers after `>= 7` external Paradiso clusters sustain `26` clean epochs plus `.40 [HUMAN_GATE]`. Flux echoes Act I's receipt digest to tombstone `0x3339c511143da4c1654d6a5210A1BBACFa10e1f3` forever and atomically sets `owner = address(0)` on `TandaTrustGuardACPHook.sol` and `TandaRiverVaultV2.sol`, keeping `72h refundExpired()` permanently unhooked and Founder `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8` at `0 $TANDA` / `50.0 B1` forever.

## Pinned Closed-Form Genesis, Conservation & Harari-Dante Equations

* **Geometric Emission Law:** `E_t = E_base * r**t * (N_t/(N_t+5000))`, `tau = 208` weeks, `K_half = 5,000`, `r = 2**(-1/208) = 0.996673108042`, `1-r = 0.003326891958`, `E_base(208) = 107,591.685924`.
* **Six-Bucket Conservation Identity (exact to 80 digits, residual `< 8e-72`):** `unalloc_vault_t + SUM(unclaimed_queue_t) + fp_buffer_t + pol_unseeded_t + circulating_plus_pol_t + cumulative_burned_t = 33,000,000.0`.
* **Harari Cross-Cluster Scale Factor:** `H_harari(N) = N/(N+2)`.
* **Dante Kinematic Extrapolation Penalty:** `P_extrap = max(0, Lambda_extrap-1.15)**2`.

## Canonical Section Skeleton (Chapters 0 to 10)

* Section 0: Five-Layer Consensus Thesis (`PoW`, `PoS`, `PoH`, `PoT`, `PoC`).
* Section 1: 90-Second Fiduciary Executive Abstract & Section 1.1 Empirical Crypto Tokenomics (`15%` single / `30%` aggregate B2+ endorser encumbrance).
* Section 2: Plain-English Fiduciary Glossary (Plain-English Clarity Standard).
* Section 3: Constitutional Principles & Zero-Fee Separation.
* Section 4: Genesis Supply Architecture & 80-Digit Geometric Conservation Proof (`33,000,000` fixed cap, `98% / 2% / 0%`, `32,340,000.000000` vault, `660,000.000000` 104-epoch POL, `tau = 208` weeks, `K_half = 5,000`, `r = 0.996673108042`, `E_base(208) = 107,591.685924`).
* Section 5: Effort-Fair 3-Pool Coalitional Shapley PoC (`40% / 35% / 25%`):
  * 5.1 Unified Pool 1 (`40%`, `K_1 = 25`, Lane 1A `70/15/15`, Lane 1B `25/60/15`, Red-Queen `0.0335%`, `depth = 256` `uint128` wei SMT).
  * 5.2 Pool 2 (`35%`, `0.5*w_amt` bilateral credit, sink fan-in divisor, CCQC `ln(1+v/50.0)`, and CHAR-RCR `26`-epoch rolling high-water mark with `3.00x` relay cap).
  * 5.3 Pool 3 (`25%`, `168h Share-Unit CVaR_0.10 * sqrt(s_min/max(TWAB, eps))` plus CCQC `sqrt`).
  * 5.4 UX Spend Comfort Ladder (`B1 to B5`, Human `50/250/1500/5000/15000`, Guest / `BYSTANDER` `25/100/300/500/500`).
* Section 6: Dimensionless Oracle-Free Burn Controller (`beta_t in [0.10, 1.50]`), Nullifier Pull-Claims (`50% / 50%` expiry split), and `5.0%/epoch` FIFO FP Appeal Remediation Buffer.
* Section 7: Live Chain-`480` Escrow Stack (`SC1 to SC10`), unpausable `72h` `0-penalty` `refundExpired()`, and Scientific HCI (`48px` interactive targets, Cowan `4+-1` navigation, AAA `#070A10` contrast).
* Section 8: Adversarial Review Attribution & Peer-Challenge Resolution Matrix.
* Section 9: Active PoC Kaizen Intake, Personalized Email & Appeal Protocol (`fluxnimbusai.com/api/contributions`, `tandabill@agentmail.to`, `tandabill-support@agentmail.to`).
* Section 10: Canonical Proof-of-Trust V5.1 & v3.3 Upgrade Stack:
  * 10.1 PoT gates ex-ante commerce without PoH hardware upfront; World ID PoH (`1.0x NSMF`) gates Phase-2 `$TANDA` pull-claims.
  * 10.2 B2+ endorser encumbrance reconciled at `15%` single-endorsement / `30%` aggregate comfort-cap headroom.
  * 10.9 Theorem T5 Two-Act Cryptographic Genesis Key Tombstone (`isTombstoned[addr]` `0->1` latch to `0x000000000000000000000000000000000000dEaD`, `[2, 1, 0]` active Genesis seats, Act I Juliet Sunset, Act II Romeo Final Sunset).

## Safe Harbor & Non-Investment Disclosure (2026 CLARITY Act & World App Store)

Phase-1 Proof-of-Contribution records are non-transferable off-chain engineering and stewardship attribution entries carrying `$0` market value today. Nothing in this specification constitutes an investment contract, solicitation, securities offering, or promise of financial return. Everyday consumer bill splits on `app.tandabill.world` operate at `$0.00` (`0 bps`) in canonical `USDC` and `WLD` with zero token gating.

## Theorem T5 Addendum: Origin Ideator WLD Covenant (Torch #0 & 95/5 Pull-Splitter)

Staged in `docs/ORIGIN_IDEATOR_WLD_COVENANT_SPEC.md` and `scripts/og_wld_covenant_model.py` (mainnet deploy gated on `.40 [HUMAN_GATE]`):

* **Role A vs Role B Bytecode Split:** `FOUNDER_POH_OG` (`0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8`) splits into Role A (`humanGateRatifier`, which burns irreversibly to `address(0)` at Checkpoint 3 alongside `TandaTrustGuardACPHook` and `TandaRiverVaultV2` owners) and Role B (`ORIGIN_IDEATOR_POH_ANCHOR`, holding non-transferable, non-tombstonable Soulbound `TANDA-TORCH #0`). `TANDA-TORCH #1` (`Nimbus`) and `#2` (`Flux`) burn on Acts I and II.
* **Immutable Chain-480 Rail B WLD Pull-Splitter:** `TandaOriginIdeatorWldCovenant` (`owner() == address(0)`, zero proxy, zero quorum override) settles every paid commercial Rail B pull above the `60 calls/hr` free developer tier in `WORLD_CHAIN_WLD` (`0x2cFc85d8E48F8EAB294be644d9E25C3030863003`): `0.002 WLD` sub-lease, `0.010 WLD` 3-seat ERC-8183 triad, `1.80 WLD` 1,000-pull pack, and `16.00 WLD` 10,000-pull pack. Exact split is `9500 bps` (`95.0%`) to active Attester/Paradiso Evaluator nodes and `500 bps` (`5.0%`) to permissionlessly sweepable `accruedOgIdeatorWld`. System breakeven stays `741` paid calls/day (`780` at `95.0%` node retention).
* **Self-Sovereign Recovery & x402 Binding:** Zero paths allow `Flux`, `Nimbus`, `Master`, or a `100%` Paradiso Quorum to change `500 bps` or `ogWldBeneficiary`. Rotation uses only (i) 2-step `7-day` timelock (`604800s`) signed by current `ogWldBeneficiary` or (ii) World ID `IWorldID.verifyProof` bound to `ORIGIN_POH_NULLIFIER_HASH`. Every initial and rotated address latches into `isHistoricalOrCurrentOgWallet` (`0 $TANDA` forever, `ERR_FORBIDDEN_SIGNER` on `TrustAttestationV2`). `packages/trust-guard` binds paid bursts to `RailBWldFeeSplit` event nonces (`ERR_X402_COVENANT_BYPASS` on bypass or replay).
* **Safe-Harbor Orthogonality (`INV-OG-04`):** Rail A peer splits stay `0 bps` (`$0.00`) forever, OG PoT standing stays neutral `50.0 B1`, and WLD covenant flows grant `0` PoT score boost and `0` PoC multiplier.