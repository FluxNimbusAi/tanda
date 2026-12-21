# POT POC V5 Canonical Specification

Canonical version V5.1, dated 2026-12-20. Card t_9d121422 (POT_Pass2.13_ReceiptSyncAndV51)
publishes this file as the mathematical SSOT for the public Proof-of-Trust V5 lane. Every
equation below is deterministic, locally defined, and reproducible from the cited reference
implementations. Zero Part-I enclave weights, spline knot tables, network friction multipliers,
deduction matrices, or private scoring constants appear anywhere in this specification.

## 0. Five-layer consensus stack

PoW -> PoS -> PoH -> PoT -> PoC. Verified humanity (PoH) gates trust attestation (PoT); trust
attestation gates contribution accounting (PoC). Each layer is a precondition of the next; no
layer can be synthesized without the layer below it.

## 1. Canonical 10-field EIP-712 TrustAttestationV2

Canonical field set (packages/trust-guard, card t_9d121415):

1. wallet (address)
2. sponsorCommitment (bytes32)
3. agentCardHash (bytes32)
4. delegationDepth (uint8, 0..3)
5. taskNonce (bytes32)
6. verifiedFloorBp (uint16, 0..10000)
7. leaseSliceUsdcMicros (uint256)
8. iat (uint40)
9. exp (uint40, with exp minus iat at most 300 seconds)
10. policyHash (bytes32)

Terminal hard rejects: ERR_ZERO_SIGNER (zero wallet or zero recovered signer), ERR_MASTER_WALLET
(the master wallet is never a lease wallet), ERR_SLICE_EXCEEDED (transaction amount above
leaseSliceUsdcMicros). The signature must recover to the attestation wallet.

## 2. CTSLP lease slice conservation

For any lineage comfort cap C_eff, the sum of active overlapping lease slices plus open escrows
never exceeds C_eff. Binding simulation (t_9d121414): 20 concurrent x402 merchants, peak
11,944,586 of 12,000,000 micros, 19 rejections. The cap genuinely binds; no float drift is
tolerated because every quantity is an integer USDC micro amount.

## 3. Kaizen builder share (builder-invariant)

The builder share is fixed at 0.70 * W_art (d phi_b / d k = 0): adding rubber-stamp reviewers
yields zero builder gain. The Kaizen artifact lane is builder-invariant; artifact credit never
bends to builder identity.

## 4. Endorsement-flow geometry

Hodge decomposition of the endorsement flow field with PNCC normalization. Spectral boundary
conductance tanh(lambda * Phi_cut); the canonical V5 order instantiates the conductance at
lambda = 4. Isolated five-human PoH rings retain 0.0; connected roommates are preserved between
0.87 and 0.91 above the 0.85 floor. Fifteen percent of B2+ endorser comfort-cap headroom is
encumbered while open B3+ obligations exist.

## 5. Share risk and canary lane

Share-level risk is bounded by a 168-hour (7-day) CVaR_0.10 tail bound. Canary HBA v2: active
canaries 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3 and
0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1 are hard-coded at 0 TANDA; the retired December-14
orphan pair 0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A and
0xf19E3F24040824D96fb95eb904d7c868f2E5db51 remains excluded from accrual, claim paths, and
reward denominators.

## 6. Harari cross-cluster scale factor (v5.1)

H_harari(N) = N / (N + 2.0) for N >= 0 distinct clusters. H(0) = 0, H(1) = 1/3, strictly
increasing in N, asymptotic to 1.

Three-pool PoC mass:

M_t = H_harari(N) * (pool1_q + pool2_q + min(pool3_q, 300000))

where pool1_q is builder mass, pool2_q is roommate mass, and pool3_q is wash mass. Pinned
consequences (scripts/pot_v51_dante_harari_sim.py, card t_9d12141d):

- Single-clique wash activity plateaus at H(1) * 300000 no matter how hard the clique churns.
- Multi-cluster clean mass is H(k) * 75000 per cluster for k clusters, strictly increasing in k;
  clean pools carry no ceiling, so builders and roommates scale cleanly.

## 7. Dante Contrapasso kinematic penalty (v5.1)

Lambda_extrap = (requested_volume_micros + circular_churn_micros) / max(M_t, 1)

P_extrap = max(0, Lambda_extrap - 1.15) ** 2

h_t <- h_t + P_extrap, applied immediately in the same step with no smoothing or lag; h_t never
decays on its own. Above the knee the penalty widens epistemic uncertainty fastest exactly where
the request book detaches from settled mass; the spike does not unwind on its own.

## 8. Purgatorio rehab

Rehab is 100 percent prefunded, moved in dust sized splits of 1000 micros. The fault clears only
when escrow covers 100 percent of it. A large fault beyond the prefund cannot be cleared by any
number of dust splits: increments accumulate, the balance drains, and the fault stays open.
Serial six-epoch forfeiting resets yield strictly negative NPV (discount 0.05 per epoch, reset
cost 100000 micros); the fully prefunded repay epoch (450000 micros value) yields strictly
positive NPV.

## 9. Harari-Dante causal law (PoC -> PoT)

Sustained Proof-of-Contribution mass is the causal generator of Proof-of-Trust standing
(PoC -> PoT). Trust standing cannot be synthesized without contribution causality; synthetic
trust without contribution causality is inadmissible. Demand-side detachment (Lambda above the
knee) widens epistemic uncertainty immediately, so wash volume running ahead of settled mass is
penalized in the same epoch it appears.

## 10. Actuarial margin and ERC-8183 three-seat independence

computeActuarialMargin(verifiedFloorBp, jobMicros, sliceMicros): raw slice headroom scaled by
1 - ((max(0, F - 12) / 88) ** 1.6), where F is the floor in percent; the result is zero when the
job exceeds the slice or the floor reaches 10000 bp.

Three seats are pairwise distinct in wallet, sponsorCommitment, and clusterId (case-insensitive
wallets), with the evaluator floor at least 6000 bp; no seat overlaps the settlement lane.
Malformed seats fail without throwing.

## 11. Chamber-1 policyHash and SMT epoch binding

Chamber-1 binds attestation policy via a policyHash commitment. Each policy epoch is anchored by
a sparse Merkle tree (SMT) root over (epoch_id, nullifier_commitment, pool1_q, pool2_q, pool3_q),
keyed by the low depth bits of the nullifier commitment (scripts/poc_smt_epoch.py, t_9d121415):
golden-pinned empty and three-row roots, insertion-order independence, inclusion proofs with
tamper rejection, and duplicate nullifiers rejected as double spends. Zero private weights are
exposed by the epoch binding.

## 12. Zero-internals gate

The stdlib-only AST gate and the zero-token gate in tests/test_pot_v51_dante_harari.py fail any
Part-I weight, spline parameter, or network secret entering the reference lane. This
specification and every file it cites stay inside that gate.

## References

- trust_guard_reference.py: canonical Python-lane reference equations (card t_9d121401).
- PR 418 (card t_9d121414): game theory proofs (CTSLP conservation, Kaizen padding closure,
  spectral boundary conductance, endorser headroom encumbrance).
- PR 419 (card t_9d121415): canonical 10-field TrustAttestationV2 lane, actuarial margin,
  ERC-8183 gate, SMT epoch PoC.
- scripts/pot_v51_dante_harari_sim.py and tests/test_pot_v51_dante_harari.py (card t_9d12141d):
  Harari-Dante engine and its pinned tests.
- Owner orders t_9d121421 (POT_Pass2.12) and t_9d121422 (POT_Pass2.13).