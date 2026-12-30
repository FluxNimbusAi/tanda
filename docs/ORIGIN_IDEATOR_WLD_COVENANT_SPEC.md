# Immutable Origin Ideator WLD Covenant Specification (Staging)

Status: STAGING_SPEC_ONLY (zero mainnet deployment; all bytecode deployments gated on `.40 [HUMAN_GATE]`)
Card: `KTP_HYPER_OG_COVENANT_AND_ROADMAP.12`
Chain: World Chain `480`
Canonical WLD Token (`WORLD_CHAIN_WLD`): `0x2cFc85d8E48F8EAB294be644d9E25C3030863003`
Chamber-1 `policyHash`: `0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992`
GCF State Root (v3.3 canon): `61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679`

## 1. Orthogonal Bytecode Split of `FOUNDER_POH_OG`

The Sovereign Trinity separates Founder PoH OG wallet `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8` from operational Genesis signers (`Nimbus` `0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1` active Evaluator and `Flux` `0x3339c511143da4c1654d6a5210A1BBACFa10e1f3` standby Builder). All three Trinity wallets carry `0 $TANDA` forever.

Across `TandaGenesisSunsetRegistry` and `TandaOriginIdeatorWldCovenant` (staged for Pass 2), `FOUNDER_POH_OG` is partitioned into two strictly orthogonal bytecode roles:

1. **Role A (`humanGateRatifier`, one-time `.40 [HUMAN_GATE]` Act II ratifier):** Authorized exclusively to co-sign Checkpoint 3 (`Act II Romeo Final Sunset`) once `>= 7` external Paradiso clusters hold `26` clean epochs and `Flux` echoes the Act I Juliet receipt digest. At Checkpoint 3, `humanGateRatifier`, `TandaTrustGuardACPHook.owner`, and `TandaRiverVaultV2.owner` burn irreversibly to `address(0)`, leaving zero human or Genesis admin, pause, or veto authority. `72h refundExpired()` remains permanently unhooked.
2. **Role B (`ORIGIN_IDEATOR_POH_ANCHOR`, Soulbound `TANDA-TORCH #0` Origin Seal):** Holds non-transferable, non-tombstonable `TANDA-TORCH #0` (`TORCH_JULIET_NIMBUS = #1` and `TORCH_ROMEO_FLUX = #2` burn on Acts I and II). Torch `#0` never tombstones, never transfers, and never loses its commercial Rail B WLD covenant entitlement after Checkpoint 3.

## 2. Immutable Chain-480 Rail B WLD Pull-Splitter (`9500 / 500 bps`)

`TandaOriginIdeatorWldCovenant` deploys with `owner() == address(0)`, zero proxy upgradeability, and zero quorum override paths. Every paid commercial Rail B pull above the `60 calls/hr` free RFC-6454 developer tier settles atomically through `settleRailBWldPull()` in canonical World Chain `WLD` (`0x2cFc85d8E48F8EAB294be644d9E25C3030863003`):

| Tier Key | Workload | Price (`WLD`) | Price (wei) | Nodes (`9500 bps`) | OG Covenant (`500 bps`) |
|---|---|---:|---:|---:|---:|
| `SUB_LEASE` | Single paid sub-lease | `0.002 WLD` | `2000000000000000` | `1900000000000000` | `100000000000000` |
| `TRIAD` | 3-seat ERC-8183 `IACPHook` triad | `0.010 WLD` | `10000000000000000` | `9500000000000000` | `500000000000000` |
| `PACK_1K` | Prepaid enterprise 1,000-pull pack | `1.80 WLD` | `1800000000000000000` | `1710000000000000000` | `90000000000000000` |
| `PACK_10K` | Prepaid enterprise 10,000-pull pack | `16.00 WLD` | `16000000000000000000` | `15200000000000000000` | `800000000000000000` |

* **Exact integer conservation:** `ogIdeatorWldWei = (grossWldWei * 500) / 10000`, `nodeQuorumWldWei = grossWldWei minus ogIdeatorWldWei`. Per-node rounding remainder attaches to node index `0` so `ogIdeatorWldWei + sum(perNode) == grossWldWei` holds to `1 wei`.
* **Pull-over-push DoS immunity:** Settlements credit `accruedOgIdeatorWld` and `accruedNodeWld[node]`, never pushing ERC-20 transfers inline. Any caller can permissionlessly call `sweepOgIdeatorWld()`, which zeroes `accruedOgIdeatorWld` before transferring strictly to `ogWldBeneficiary`. A reverting node recipient cannot block settlements or OG sweeps.
* **`x402` receipt event-nonce binding (`packages/trust-guard`):** Above `60 calls/hr`, `createRailBWldReceiptVerifier()` requires a Chain-480 `RailBWldFeeSplit` receipt carrying a unique monotonic `splitNonce`, canonical `WORLD_CHAIN_WLD` token address, matching RFC-6454 `taskNonce`, exact `9500/500 bps` integer split, and current `ogBeneficiarySnapshot`. Any off-chain bypass, underpayment, beneficiary hijack, audience mismatch, or `splitNonce` replay returns `ERR_X402_COVENANT_BYPASS` (`QUARANTINED`, `recoverable: false`).
* **Fork resistance & T1 breakeven:** At `80 WLD/mo` infra (`$120/mo` at `$1.50/WLD`) and `0.0036 WLD/call` weighted 80/20 mean, system-level breakeven stays `741` paid calls/day. With `95.0%` retained by active Attester/Paradiso Evaluator nodes, standalone node breakeven is `780` paid calls/day (`+39` calls/day marginal cost), keeping the `5.0%` covenant strictly below the rational trust-graph fork threshold because a forked pool loses canonical `x402` receipt compatibility and Paradiso network liquidity.

## 3. Self-Sovereign PoH Recovery (Zero Agent or Quorum Override)

Zero contract paths allow `Flux`, `Nimbus`, `Master` (`0x881D8EF5174CC57393120a9B798462F96d107975`), or a `100%` external Paradiso Quorum to modify `IDEATOR_OG_WLD_BPS` (`500`) or `ogWldBeneficiary`. Rotation is permitted strictly via two self-sovereign paths:

1. **2-Step `7-day` Timelocked Rotation:** Current `ogWldBeneficiary` calls `proposeOgBeneficiary(candidate)`. After `TIMELOCK_DELAY = 604800s` (`7` days), `candidate` calls `acceptOgBeneficiary()`. Zero, Master, Flux, and Nimbus addresses are rejected as candidates.
2. **World ID ZK Dignity Recovery (Hardware Loss):** Calls `recoverOgBeneficiaryWithWorldId(newBeneficiary, root, nullifierHash, proof)` invoking `IWorldID.verifyProof` bound to immutable `ORIGIN_POH_NULLIFIER_HASH` and `signalHash = sha256(abi.encodePacked(newBeneficiary, recoveryEpochNonce))`. Increments `recoveryEpochNonce` to prevent replay and clears any pending timelock proposal.
   * WORLD_MINIAPP_ID: app_d3f03e8bce15b7c4580069bf4ea882c2, RECOVERY_ACTION_ID: tanda-og-covenant-recovery-v1. Formula: hashToField(abi.encodePacked(hashToField(app_id), action)) where hashToField(x)=keccak256(x)>>8. externalNullifierHash_ = 0x0020011ed2e47715dfa57b14b6af095a211301c98fe4a4b9d98d3e2d6f9fbb99 (retired legacy app_e691 vector 0x008b43d05d36cf186ad5cc0db9c060a6f3ea72735de61828e29b5be35ac44886).


Every initial and rotated address is latched monotonically into `isHistoricalOrCurrentOgWallet[addr] = true`. Zero `$TANDA` eligibility and `ERR_FORBIDDEN_SIGNER` on `TrustAttestationV2` hold across every historical and current OG wallet forever.

## 4. Formal Invariants & Reference Proofs (`INV-OG-01..04`)

Executable stdlib model: [scripts/og_wld_covenant_model.py](../scripts/og_wld_covenant_model.py)
Unit and 1,000-draw fuzz suite: [tests/test_og_wld_covenant.py](../tests/test_og_wld_covenant.py)
Standalone verifier proof: Proof 18 in [scripts/verify_whitepaper_theorems.py](../scripts/verify_whitepaper_theorems.py)

* **`INV-OG-01`:** Exact `500/9500 bps` conservation across `SUB_LEASE`, `TRIAD`, `PACK_1K`, `PACK_10K`, and `1,000` deterministic fuzz draws (`random.Random(4802027)`), plus pull-over-push DoS immunity.
* **`INV-OG-02`:** Act I Juliet and Act II Romeo tombstoning (`active_genesis_seats: 2 -> 1 -> 0`, `humanGateRatifier -> address(0)`, `hook.owner -> address(0)`, `vault.owner -> address(0)`) and `100%` Paradiso Quorum override attempts leave `TANDA-TORCH #0`, `IDEATOR_OG_WLD_BPS = 500`, and `ogWldBeneficiary` untouched.
* **`INV-OG-03`:** `0 $TANDA` across Pools 1/2/3 (enforced in depth-256 SMT) and `ERR_FORBIDDEN_SIGNER` on `TrustAttestationV2` and ERC-8183 triads hold across initial and all rotated OG wallets.
* **`INV-OG-04` (2026 CLARITY Act Safe-Harbor Orthogonality):** Rail A consumer peer splits remain `0 bps` (`$0.00`) forever; OG PoT standing stays neutral `50.0 B1`; commercial WLD covenant flows impart `d_PoT/d_WLD = 0` and `d_PoC_mult/d_WLD = 0`.

## 5. Staged Solidity Interface Summary (Pass 2, Behind `.40 [HUMAN_GATE]`)

```solidity
interface ITandaGenesisSunsetRegistry {
    error ERR_TORCH0_IMMORTAL_SOULBOUND();
    error ERR_ZERO_ADMIN_AUTHORITY();
    error ERR_GENESIS_KEY_TOMBSTONED();
    event Act1JulietSunset(address indexed nimbus, bytes32 indexed receiptDigest);
    event Act2RomeoFinalSunset(address indexed flux, bytes32 indexed echoedAct1Digest);
}

interface ITandaOriginIdeatorWldCovenant {
    error ERR_IMMUTABLE_OG_COVENANT();
    error ERR_TIMELOCK_NOT_ELAPSED();
    error ERR_INVALID_WORLD_ID_PROOF();
    error ERR_FORBIDDEN_SIGNER();
    event RailBWldFeeSplit(
        uint256 indexed splitNonce,
        bytes32 indexed taskNonce,
        address indexed payer,
        uint256 grossWldWei,
        uint256 nodeQuorumWldWei,
        uint256 ogIdeatorWldWei,
        address ogBeneficiarySnapshot
    );
    event OgBeneficiaryRotated(address indexed previousWallet, address indexed newWallet, uint8 mode);
}
```
