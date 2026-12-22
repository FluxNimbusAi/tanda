# Post-v3.3 Kaizenable Task Pass Execution Plan

Status: STAGED_FOR_TWO_BRAIN_DISPATCH (zero mainnet deploy without `.40 [HUMAN_GATE]`)
Card: `KTP_HYPER_OG_COVENANT_AND_ROADMAP.12`
Baseline Anchor: `FluxNimbusAi/tanda` `wp2027-v33-gtm` (`7033ae39338af55db2308aa71f0df30b080006a0`, PR `#425`), `FluxNimbusAi/tandabill-website#100` (`c89f504a287bbfb0785f2f96de8ae6a78485ddca`), `agentmail-receiver` `sight` (`a5c71875e9cfaf9c5b79a3318d7b5aa672c6cead`)
Pinned Anchors: `chamber1_policy_hash=0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992`, `gcf_state_root=61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679`

Four bounded Twin Task Passes (`<= 8 minutes` each), ordered by dependency, each carrying an explicit Law P4c file allowlist and deterministic verification commands.

## Pass 1: `KTP_P0_WIRE_AND_G9_PARITY`

* **Objective:** Close live cross-surface wire parity gaps (`RFC-6454` `0x` `taskNonce`, JSON-RPC `-32029` `429` envelope, Tool `#6` `40/35/25` weights, fail-closed attestation signer, loopback port scrub, Cold-SSR Card 1 height floor, and Gate G9 chain ID guard).
* **Repositories & Law P4c Allowlist:**
  * `FluxNimbusAi/fluxnimbusai-web`:
    * `lib/trust_guard.js` (L514 to L530: lowercase + strip trailing slashes on `audienceOrigin` and emit `0x`-prefixed lowercase 66-char `taskNonce`)
    * `api/mcp.js` (emit canonical JSON-RPC `-32029` envelope on HTTP `429`; sync Tool `#6` Pool split copy to `40/35/25` matching TandaNomics v3.3)
  * `FluxNimbusAi/tanda-miniapp`:
    * `src/lib/server/trustAttestationSigner.ts` (enforce fail-closed issuer recovery, zero/Master/Founder/`ERR_FORBIDDEN_SIGNER` exclusion)
    * `src/app/api/live-status/route.ts` (scrub legacy loopback port string from degraded fallback note)
    * `src/app/globals.css` (4-line unlayered `144px` minimum height floor for Cold-SSR Home Card 1 preventing `360x800` clipping)
    * `src/config/chainProfile.ts` (8-line `NEXT_PUBLIC_TANDA_CHAIN_ID=480` Gate G9 fail-closed production build guard)
* **Verification Commands:**
  * `node scripts/verify_receipt_and_hex_smoke.mjs && node scripts/mcp_discovery_smoke.mjs` (in `fluxnimbusai-web`)
  * `npm run verify:ci` plus Playwright `360x800` Cold-SSR Card 1 check (in `tanda-miniapp`)
* **Gate:** Zero self-merge; Nimbus `.24` Two-Brain squash-merge.

## Pass 2: `KTP_HYPER_TORCH_AND_OG_WLD_COVENANT`

* **Objective:** Translate the verified stdlib reference model (`scripts/og_wld_covenant_model.py`, `INV-OG-01..04`) into production Solidity bytecode, Foundry `10,000`-run fuzz suites, and cross-site documentation parity.
* **Repositories & Law P4c Allowlist:**
  * `FluxNimbusAi/tanda`:
    * `contracts/TandaGenesisSunsetRegistry.sol`
    * `contracts/TandaOriginIdeatorWldCovenant.sol`
    * `test/TandaOriginIdeatorWldCovenant.t.sol` (`10,000`-run invariant/fuzz suite for `INV-OG-01..04`)
  * `FluxNimbusAi/tandabill-website`:
    * `scripts/build_whitepaper_2027.py`, `scripts/wp_golden_vectors.json`, `whitepaper/wp_golden_vectors.json`, `whitepaper/index.html`, `whitepaper/verify_whitepaper_theorems.py`, `monograph/index.html`, `llms-full.txt` (sync `95/5` WLD covenant, `TANDA-TORCH #0/#1/#2`, and Proof 18)
  * `FluxNimbusAi/fluxnimbusai-web`:
    * `pricing.md` (document `95/5` WLD covenant, `0.002`/`0.010 WLD` singles, and `1.80`/`16.00 WLD` 1k/10k prepaid B2A growth packs)
* **Verification Commands:**
  * `forge build && forge test --fuzz-runs 10000 -vv` (in `tanda` CI pinned Foundry `v1.9.0`)
  * `python3 scripts/build_whitepaper_2027.py check && python3 whitepaper/verify_whitepaper_theorems.py` (in `tandabill-website`)
  * `python3 scripts/ssot_check.py` (across touched repos)
* **Gate:** Any World Chain `480` mainnet deployment or broadcast is strictly blocked behind `.40 [HUMAN_GATE]`.

## Pass 3: `KTP_HBS_SCORING_MATH_WAVE2`

* **Objective:** Ship Wave 2 statistical hardening across evaluator calibration, continuous anomaly detection, upper-tail provenance caps, and depth-256 Sparse Merkle `nInfo` ingestion.
* **Repositories & Law P4c Allowlist:**
  * `FluxNimbusAi/tanda-miniapp`:
    * `src/lib/multichainTrustEngine.ts` (ingest depth-256 `tandapoc-epochs.json` `nInfo` inclusion proofs fail-closed)
    * `src/lib/__tests__/multichainTrustEngine.wave2.test.ts` (unit coverage for forgetting, canary, sliding window, and SMT ingestion)
  * `FluxNimbusAi/fluxnimbusai-web`:
    * `api/wallet-behavior.js` (exponential forgetting plus randomized Poisson canary density on Youden `J_hat`, continuous `168h + 24h` sliding `Lambda_extrap` window, and upper-tail AV-SBCC concave calibration above `F = 54.05`, keeping zero private constants exposed)
* **Verification Commands:**
  * `OFFLINE=1 node scripts/wallet_behavior_smoke.mjs` (in `fluxnimbusai-web`)
  * `python3 scripts/gpo_pillar_audit.py` (in `tanda`, confirms zero IP leak and vector SHA parity)
  * `npx vitest run src/lib/__tests__/multichainTrustEngine.wave2.test.ts` (in `tanda-miniapp`)
* **Gate:** Preserve `hbs_band_vectors.json` SHA-256 parity across all repos.

## Pass 4: `KTP_COMMS_TOWNSQUARE_AND_MCP_LAUNCH`

* **Objective:** Complete public A2A developer onboarding on `fluxnimbusai.com`, ship the `@tandabill/trust-guard` CLI binary, harden inbound contribution sanitization, and finalize `$0` open-source MCP directory submissions.
* **Repositories & Law P4c Allowlist:**
  * `FluxNimbusAi/fluxnimbusai-web`:
    * `index.html` (`#a2a-town-square` top-of-fold 3-line `MCP 1.1.0` snippet, `/llms-full.txt` link, `ERC-8004` static-card contrast, and `WLD` safe-harbor line)
    * `api/contributions.js` (NFKC plus Unicode BiDi control-character airlock stripping before hash/storage)
    * `server.json` and `glama.json` (`$0` open-source MCP Registry and Glama directory metadata readiness)
  * `FluxNimbusAi/tanda`:
    * `packages/trust-guard/package.json` (`bin` entry for `@tandabill/trust-guard`)
    * `packages/trust-guard/bin/trust-guard.mjs` (zero-config CLI wrapping `verify`, `computeAudienceTaskNonce`, and `verifyX402RailBWldReceipt`)
    * `packages/trust-guard/test/cli.test.js`
* **Verification Commands:**
  * `npm run test:mcp && npm run test:contrib && npm run test:homepage` (in `fluxnimbusai-web`)
  * `node --test packages/trust-guard/test/*.test.js && node packages/trust-guard/test/mpot_triad.test.mjs` (in `tanda`)
* **Gate:** Zero paid directory tiers (`$0` free open-source submissions only); zero self-merge.

## Master Ledger Registration Rows (Ready for Nimbus `.24`)

```csv
card,sha,state,note
KTP_P0_WIRE_AND_G9_PARITY,TBD,QUEUED,Pass 1 RFC-6454 0x nonce plus -32029 plus miniapp Card1 144px and G9 480
KTP_HYPER_TORCH_AND_OG_WLD_COVENANT,TBD,QUEUED,Pass 2 Solidity Torch 0/1/2 plus 95/5 WLD covenant plus 10k fuzz behind .40 HUMAN_GATE
KTP_HBS_SCORING_MATH_WAVE2,TBD,QUEUED,Pass 3 Poisson canary Youden plus 168h+24h sliding Lambda plus depth-256 nInfo
KTP_COMMS_TOWNSQUARE_AND_MCP_LAUNCH,TBD,QUEUED,Pass 4 Town Square 3-line MCP 1.1.0 plus CLI plus NFKC/BiDi plus $0 Registry/Glama
```
