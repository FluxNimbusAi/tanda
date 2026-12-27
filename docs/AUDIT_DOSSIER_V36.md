# AUDIT DOSSIER V3.6 (Gate G1, Flagship)

Status: this dossier is the Gate G1 auditor reference for the v3.6 flagship release. It replaces the stale V3.4 dossier. The file docs/AUDIT_DOSSIER_V34.md is left untouched for historical traceability. All statements below are reproducible offline from the repository at branch main, Whitepaper v3.6, 17 Theorems, 50/50 Proofs, trust-guard v3.6.1.

## 1. Scope of the v3.6 flagship

The audited surface is exactly six Solidity contracts: contracts/TandaToken.sol, contracts/TandaRiverVaultV2.sol, contracts/POLVault104.sol, contracts/TandaGenesisSunsetRegistry.sol, contracts/TandaOriginIdeatorWldCovenant.sol, contracts/TandaRouter.sol; plus off-chain x402 USDC quote parity, usdcToTorch0 == 0 verified in trust-guard 3.6.1, 66293 B, SHA-256 632e80be3e5fd899f9c3b552cace95c4d0d0e1be4198c762d3d39b379f4d3cf1; and the companion SDK package tandabill-trust-guard-3.6.1.tgz. The prior SDK build 3.6.0.tgz is immutable, exactly 62,291 bytes, SHA-256 afd58cc8984dd40fdf69d487dd40355f97c1abfa0dda18029331e2b8f65668bb, and is preserved untouched. The new 3.6.1.tgz is additive and does not mutate the 3.6.0 artifact.

## 2. Constitutional and OCC 12 C.F.R. Part 15 locks

The following invariants are hard locks and are enforced at review and test time:

* Effective date discipline: every lock below is pre-2027-01-18.
* Rail A: $0.00 at 0 bps, forever. No fee path exists for Rail A.
* Refunds: refundExpired() runs inside a 72 hour window with zero penalty.
* Share integrity: Active_PoC_Share_t == 100.0%.
* Privacy: pii_bytes == 0 on every persisted and emitted record.
* Pin hygiene: a 6 address zero-pin table is in force: 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8, 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1, 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3, 0x9a59fD7274084429fA11EA5575C509a7682062B3, 0xFBF30eB4998048d17321Fb916366469bc6308aCC, 0x881D8EF5174CC57393120a9B798462F96d107975; plus tombstone sink 0x000000000000000000000000000000000000dEaD.
* Training: TRAIN-2 is PAUSED_NO_GO.
* Store: Store-FROZEN under tanda-miniapp#569.
* Market value: market_value_usd: 0.

## 3. Settlement matrix, 7 assets across 6 chains, x402 V2

The x402 V2 settlement matrix covers 7 assets across 6 chains:

* eip155:480: USDC, plus WLD at 9500/500 bps through mulDivUp with a +1 wei rounding rule.
* Base, chain 8453.
* ETH mainnet, chain 1.
* Polygon, chain 137: bridged IOU tokens are rejected with ERR_BRIDGED_IOU_USDC_FORBIDDEN.
* Arbitrum, chain 42161.
* OP, chain 10.
* Fee invariant: usdcToTorch0 == 0.
* Daily breakeven: 741 gross / 741 net USDC / 780 net WLD.

## 4. Theorem proofs and Monte Carlo regimes

All 17 theorems, T1 through T17, are proven with 50/50 stdlib proofs. The adversarial Monte Carlo campaign uses seed=20270118 with 500 trials per regime, 10 regimes for 5,000 trials total, and reports 0 breaches across every regime:

* sybil_swarm
* wash_ring
* pool1_flood
* whale_injection
* cartel_slashing
* commitment_frontrun
* burst_starve_t9
* a2a_coldstart_sybil_ev_cartel
* erc8004_nft_resale_uri_hijack_ring
* decoy_cartel_self_gas_ctslp_twap_v34

Adversarial challenge ledger: 22 challenges total, 17 KZN-WP27 plus 5 KZN-START; 2000 bps subcap; registry SHA-256 a4f68f7b1a4c2dff1b5deb9b4f76dea28d7ee7da2356487cbcbf74d5166d4dfa; vectors SHA-256 ba04717756a1de7030d2a5cdc9a5c6bfb776e37d37cd8fd9252d048bd61dbc37.

## 5. Build summary and auditor notes

Foundry with solc 0.8.24 compiles 18/18. Auditor note #476 records the cap-before-bitmap check ordering at TandaRiverVaultV2.sol:L558. The following DML5 items are closed: P2-PRE-KV-COMMITMENT-BIND, P3-RETRY-ECHO-ORDER, the equality check sibRaw.equals(curZ), and the multi-epoch flow verifyStewardPocNInfo.

## 6. Algorithm 3 byte-packing reconciliation ledger

The Algorithm 3 ledger reconciles the following byte sizes and digests:

* 83 bytes, TANDAPOC_CLAIM_V2, field widths 17+2+8+4+20+32, digest 0x8a704a541f8976e2cc75c7d34342115ab546501b9d3ec815a626cc8698928c14.
* 97 bytes, RFC-6962 Chain-480 leaf, field widths 1+8+20+4+32+10+10+10+1+1, digest 0xaecd54ff1f92bca82f00e359fca1dda614a20bfff5c82379366d4de807b605cd.
* 65 bytes, internal node and empty_root_Z256, field widths 1+32+32, digest 0xca35b60c4cbb11bc17b902989f14c51d764dfb865e9ade93d57df3def62a1e05.
* 160 bytes, EIP-712 PocClaimV2, field widths 32*5, typehash 0x2266bdf959eb7f48726d62b1a788262d7305ec981a31c33ce79e0fec627c51a6.

Disambiguation: the 97 byte RFC-6962 leaf is distinct from the TSE-P1-LF 97 byte record and from the Stage-1 capability 97 byte record. Size alone does not identify a record; the domain tag does.

## 7. Reproducible offline commands

Every claim in this dossier can be re-verified offline with the following commands:

* python scripts/run_g1_audit_suite.py
* python scripts/verify_whitepaper_theorems.py
* python scripts/monte_carlo_adversarial_2027.py
* python scripts/poc_smt_epoch.py
* python -m unittest tests/test_poc_smt_epoch.py
