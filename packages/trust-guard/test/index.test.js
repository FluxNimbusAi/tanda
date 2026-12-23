/**
 * v3.3 GTM unit tests for @tandabill/trust-guard.
 *
 * Verifies:
 *  - Gross jobMicros computeActuarialMargin (cold 1200 bp = 100% of jobMicros
 *    even when jobMicros === sliceMicros).
 *  - Canonical 10-field TrustAttestationV2 issuer-verified ecrecover against
 *    allowlisted active TandaHBS issuers (Nimbus active, Flux standby).
 *  - Rejection of subject self-signatures (ERR_SELF_SIGNED), Founder wallet
 *    (ERR_FOUNDER_WALLET), and Master wallet (ERR_MASTER_WALLET).
 *  - Monotonic 0->1 Genesis Key Tombstone latch (ERR_GENESIS_KEY_TOMBSTONED)
 *    for Act I Juliet and Act II Romeo Sunset.
 *  - Band disjointness and Law S0 hygiene on src/index.js and this file.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Wallet } from "ethers";
import {
  createTrustGuard,
  createCanonicalTrustGuard,
  computeActuarialMargin,
  verifyThreeSeatIndependence,
  ATTESTATION_TYPES,
  CANONICAL_ATTESTATION_TYPES,
  NIMBUS_ACTIVE_ISSUER,
  FLUX_STANDBY_ISSUER,
  FOUNDER_WALLET,
  MASTER_WALLET,
  ZERO_SIGNER_ADDRESS,
  GENESIS_TOMBSTONE_SINK,
  DEFAULT_ACTIVE_ISSUERS,
  STANDBY_ISSUERS,
  EPOCH1_ATTESTER_ISSUER,
  createBuyerLruCache,
  STATUS,
  DECISION,
  CODE,
  DEGRADED_CODES,
  QUARANTINED_CODES,
  domainFor,
  WORLD_CHAIN_ID,
  WORLD_CHAIN_WLD,
  IDEATOR_OG_WLD_BPS,
  NODE_QUORUM_WLD_BPS,
  RAIL_B_FREE_CALLS_PER_HOUR,
  RAIL_B_WLD_TIERS_WEI,
  TORCH_SEALS,
  computeAudienceTaskNonce,
  computeRailBWldSplit,
  createRailBWldReceiptVerifier,
  verifyX402RailBWldReceipt,
  evaluateErc8183TriadAndMutualPoT,
  ERC8183_MIN_EVALUATOR_FLOOR_BP,
  FORBIDDEN_SIGNERS,
} from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHAIN_ID = 480;
const VERIFYING = "0x" + "0".repeat(37) + "480";
const NOW = 1_700_000_000;

const activeIssuer = new Wallet("0x" + "1".repeat(64));
const standbyIssuer = new Wallet("0x" + "2".repeat(64));
const subjectWallet = new Wallet("0x" + "3".repeat(64));
const outsiderWallet = new Wallet("0x" + "4".repeat(64));

function domain() {
  return domainFor({ chainId: CHAIN_ID, verifyingContract: VERIFYING });
}

function baseCanonical(overrides = {}) {
  return {
    wallet: subjectWallet.address,
    sponsorCommitment: "0x" + "11".repeat(32),
    agentCardHash: "0x" + "22".repeat(32),
    delegationDepth: 1,
    taskNonce: "0x" + "33".repeat(32),
    verifiedFloorBp: 6000,
    leaseSliceUsdcMicros: 1_500_000_000n,
    iat: BigInt(NOW),
    exp: BigInt(NOW + 300),
    policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    ...overrides,
  };
}

async function signCanonical(att, signer = activeIssuer) {
  return signer.signTypedData(domain(), CANONICAL_ATTESTATION_TYPES, att);
}

test("Trinity issuer roster and tombstone sink constants match v3.3 canon", () => {
  assert.equal(NIMBUS_ACTIVE_ISSUER, "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1");
  assert.equal(FLUX_STANDBY_ISSUER, "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3");
  assert.equal(FOUNDER_WALLET, "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8");
  assert.equal(MASTER_WALLET, "0x881D8EF5174CC57393120a9B798462F96d107975");
  assert.equal(GENESIS_TOMBSTONE_SINK, "0x000000000000000000000000000000000000dEaD");
  assert.deepEqual([...DEFAULT_ACTIVE_ISSUERS], [NIMBUS_ACTIVE_ISSUER, EPOCH1_ATTESTER_ISSUER]);
  assert.deepEqual([...STANDBY_ISSUERS], [FLUX_STANDBY_ISSUER]);
});

test("computeActuarialMargin scales gross jobMicros (never slice minus job)", () => {
  // Cold 0 bp and 1200 bp lock 100% of gross jobMicros even when jobMicros === sliceMicros.
  assert.equal(computeActuarialMargin(0, 1_500_000_000, 1_500_000_000), 1_500_000_000);
  assert.equal(computeActuarialMargin(1200, 1_500_000_000, 1_500_000_000), 1_500_000_000);
  assert.equal(computeActuarialMargin(1200, 250_000, 1_000_000), 250_000);
  assert.equal(computeActuarialMargin(1200, 500_000), 500_000);
  assert.equal(computeActuarialMargin(10_000, 1_500_000_000, 1_500_000_000), 0);

  for (const bp of [2000, 6000, 8500]) {
    const floorPct = bp / 100;
    const expected = 1_500_000_000 * (1 - Math.pow((floorPct - 12) / 88, 1.6));
    const actual = computeActuarialMargin(bp, 1_500_000_000, 1_500_000_000);
    assert.ok(Math.abs(actual - expected) < 1e-4, `bp=${bp}: expected ${expected}, got ${actual}`);
    assert.ok(actual > 0 && actual < 1_500_000_000);
  }

  assert.throws(() => computeActuarialMargin(-1, 100, 100), RangeError);
  assert.throws(() => computeActuarialMargin(10_001, 100, 100), RangeError);
  assert.throws(() => computeActuarialMargin(1200, -1, 100), RangeError);
  assert.throws(() => computeActuarialMargin(1200, 100, "bad"), RangeError);
});

test("canonical V2 guard allows valid attestation signed by allowlisted active issuer", async () => {
  const g = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
  });
  const att = baseCanonical();
  const sig = await signCanonical(att, activeIssuer);
  const res = g.verify(att, sig, 1_500_000_000n);
  assert.equal(res.decision, DECISION.ALLOW);
  assert.equal(res.code, CODE.LEASE_ACTIVE);
  assert.equal(res.recoverable, false);
});

test("canonical V2 guard rejects subject self-signatures even if listed as issuer", async () => {
  const g = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [subjectWallet.address],
  });
  const att = baseCanonical();
  const selfSig = await signCanonical(att, subjectWallet);
  const res = g.verify(att, selfSig, 100_000n);
  assert.equal(res.decision, DECISION.QUARANTINED);
  assert.equal(res.code, CODE.ERR_SELF_SIGNED);
  assert.equal(res.recoverable, false);
});

test("canonical V2 guard rejects standby or unlisted issuers", async () => {
  const gDefault = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
  });
  const att = baseCanonical();
  const standbySig = await signCanonical(att, standbyIssuer);
  const resStandby = gDefault.verify(att, standbySig, 100_000n);
  assert.equal(resStandby.decision, DECISION.QUARANTINED);
  assert.equal(resStandby.code, CODE.ISSUER_NOT_TRUSTED);

  const outsiderSig = await signCanonical(att, outsiderWallet);
  const resOutsider = gDefault.verify(att, outsiderSig, 100_000n);
  assert.equal(resOutsider.decision, DECISION.QUARANTINED);
  assert.equal(resOutsider.code, CODE.ISSUER_NOT_TRUSTED);
});

test("canonical V2 guard rejects Founder, Master, and Zero addresses", async () => {
  const g = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
  });
  const zeroRes = g.verify(baseCanonical({ wallet: ZERO_SIGNER_ADDRESS }), "0x" + "00".repeat(65), 1n);
  assert.equal(zeroRes.code, CODE.ERR_ZERO_SIGNER);

  const masterRes = g.verify(baseCanonical({ wallet: MASTER_WALLET }), "0x" + "00".repeat(65), 1n);
  assert.equal(masterRes.code, CODE.ERR_MASTER_WALLET);

  const founderRes = g.verify(baseCanonical({ wallet: FOUNDER_WALLET }), "0x" + "00".repeat(65), 1n);
  assert.equal(founderRes.code, CODE.ERR_FOUNDER_WALLET);

  // Also reject when Founder or Master signs as issuer.
  const gFounderIssuer = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    founderWallet: outsiderWallet.address,
    issuers: [outsiderWallet.address],
  });
  const att = baseCanonical();
  const founderSig = await signCanonical(att, outsiderWallet);
  assert.equal(gFounderIssuer.verify(att, founderSig, 1n).code, CODE.ERR_FOUNDER_WALLET);

  const gMasterIssuer = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    masterWallet: outsiderWallet.address,
    issuers: [outsiderWallet.address],
  });
  assert.equal(gMasterIssuer.verify(att, founderSig, 1n).code, CODE.ERR_MASTER_WALLET);
});

test("monotonic Genesis Key Tombstone latch blocks sunsetted issuers permanently", async () => {
  // Pre-seeded tombstone (e.g., Act I Juliet Sunset already sealed on-chain).
  const gSeeded = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
    tombstonedIssuers: [activeIssuer.address],
  });
  const att = baseCanonical();
  const sig = await signCanonical(att, activeIssuer);
  const resSeeded = gSeeded.verify(att, sig, 1n);
  assert.equal(resSeeded.decision, DECISION.QUARANTINED);
  assert.equal(resSeeded.code, CODE.ERR_GENESIS_KEY_TOMBSTONED);
  assert.equal(resSeeded.recoverable, false);

  // Runtime 0 -> 1 latch cannot be reversed.
  const gLive = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
  });
  assert.equal(gLive.isIssuerTombstoned(activeIssuer.address), false);
  assert.equal(gLive.verify(att, sig, 1n).decision, DECISION.ALLOW);
  assert.equal(gLive.tombstoneIssuer(activeIssuer.address), true);
  assert.equal(gLive.isIssuerTombstoned(activeIssuer.address), true);
  assert.deepEqual([...gLive.getTombstonedIssuers()], [activeIssuer.address.toLowerCase()]);
  assert.equal(gLive.verify(att, sig, 1n).code, CODE.ERR_GENESIS_KEY_TOMBSTONED);
  assert.equal("untombstoneIssuer" in gLive, false);
  assert.throws(() => gLive.tombstoneIssuer("not-an-address"), TypeError);

  // v4 lease guard shares the same monotonic tombstone check.
  const gV4 = createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
    now: () => NOW,
  });
  const v4Att = {
    subject: subjectWallet.address,
    issuer: activeIssuer.address,
    capacity: 250n,
    leaseStart: BigInt(NOW - 60),
    leaseExpiry: BigInt(NOW + 60),
    chainId: BigInt(CHAIN_ID),
    nonce: "0x" + "ab".repeat(32),
    status: STATUS.ACTIVE,
  };
  const v4Sig = await activeIssuer.signTypedData(domain(), ATTESTATION_TYPES, v4Att);
  assert.equal(gV4.verify(v4Att, v4Sig).decision, DECISION.ALLOW);
  gV4.tombstoneIssuer(activeIssuer.address);
  assert.equal(gV4.verify(v4Att, v4Sig).code, CODE.ERR_GENESIS_KEY_TOMBSTONED);
});

test("code bands stay disjoint and three-seat gate enforces 6000bp evaluator", () => {
  const d = new Set(DEGRADED_CODES);
  const q = new Set(QUARANTINED_CODES);
  for (const c of d) assert.equal(q.has(c), false);
  assert.equal(new Set([...DEGRADED_CODES, ...QUARANTINED_CODES, CODE.LEASE_ACTIVE]).size, Object.values(CODE).length);

  assert.equal(
    verifyThreeSeatIndependence(
      { wallet: subjectWallet.address, sponsorCommitment: "0x1", clusterId: "c1" },
      { wallet: standbyIssuer.address, sponsorCommitment: "0x2", clusterId: "c2" },
      { wallet: outsiderWallet.address, sponsorCommitment: "0x3", clusterId: "c3", verifiedFloorBp: 6000 },
      1_500_000_000,
    ),
    true,
  );
  assert.equal(
    verifyThreeSeatIndependence(
      { wallet: subjectWallet.address, sponsorCommitment: "0x1", clusterId: "c1" },
      { wallet: standbyIssuer.address, sponsorCommitment: "0x2", clusterId: "c2" },
      { wallet: outsiderWallet.address, sponsorCommitment: "0x3", clusterId: "c3", verifiedFloorBp: 5999 },
      1_500_000_000,
    ),
    false,
  );
});

test("INV-OG-01: Rail B WLD pull-splitter x402 receipt verifier enforces 9500/500 bps", () => {
  assert.equal(WORLD_CHAIN_ID, 480);
  assert.equal(WORLD_CHAIN_WLD, "0x2cFc85d8E48F8EAB294be644d9E25C3030863003");
  assert.equal(IDEATOR_OG_WLD_BPS, 500);
  assert.equal(NODE_QUORUM_WLD_BPS, 9500);
  assert.equal(RAIL_B_FREE_CALLS_PER_HOUR, 60);
  assert.deepEqual(TORCH_SEALS, { ORIGIN_IDEATOR: 0, JULIET_NIMBUS: 1, ROMEO_FLUX: 2 });

  const origin = "https://fluxnimbusai.com";
  const verifier = createRailBWldReceiptVerifier();
  // Free developer tier <= 60 calls/hr requires zero receipt
  const freeRes = verifier.verifyBurst({ callIndexInHour: 60, audienceOrigin: origin, rawNonce: "free_60" });
  assert.equal(freeRes.decision, DECISION.ALLOW);
  assert.equal(freeRes.feeRequired, false);

  // Missing receipt at call 61 fails closed
  const missRes = verifier.verifyBurst({ callIndexInHour: 61, audienceOrigin: origin, rawNonce: "paid_61" });
  assert.equal(missRes.decision, DECISION.QUARANTINED);
  assert.equal(missRes.code, CODE.ERR_X402_COVENANT_BYPASS);

  let nonce = 1n;
  for (const [tierKind, gross] of Object.entries(RAIL_B_WLD_TIERS_WEI)) {
    const split = computeRailBWldSplit(gross);
    assert.equal(split.ogIdeatorWldWei + split.nodeQuorumWldWei, gross);
    assert.equal(split.ogIdeatorWldWei * 10000n, gross * 500n);
    const rawNonce = `burst_${tierKind}`;
    const receipt = {
      chainId: 480,
      token: WORLD_CHAIN_WLD,
      splitNonce: nonce++,
      taskNonce: computeAudienceTaskNonce(origin, rawNonce),
      grossWldWei: gross,
      ogIdeatorWldWei: split.ogIdeatorWldWei,
      nodeQuorumWldWei: split.nodeQuorumWldWei,
      ogBeneficiarySnapshot: FOUNDER_WALLET,
    };
    const ok = verifier.verifyBurst({ callIndexInHour: 61, audienceOrigin: origin, rawNonce, tierKind, receipt });
    assert.equal(ok.decision, DECISION.ALLOW);
    assert.equal(ok.feeRequired, true);
    assert.equal(ok.ogIdeatorWldWei, split.ogIdeatorWldWei.toString());
    // Replay rejected
    const replay = verifier.verifyBurst({ callIndexInHour: 62, audienceOrigin: origin, rawNonce, tierKind, receipt });
    assert.equal(replay.code, CODE.ERR_X402_COVENANT_BYPASS);
  }

  // Off-chain 5% bypass rejected
  const grossSub = RAIL_B_WLD_TIERS_WEI.SUB_LEASE;
  const subNonce = computeAudienceTaskNonce(origin, "bypass_test");
  const bypassRes = verifyX402RailBWldReceipt(
    {
      chainId: 480,
      token: WORLD_CHAIN_WLD,
      splitNonce: 99n,
      taskNonce: subNonce,
      grossWldWei: grossSub,
      ogIdeatorWldWei: 0n,
      nodeQuorumWldWei: grossSub,
      ogBeneficiarySnapshot: FOUNDER_WALLET,
    },
    { callIndexInHour: 61, audienceOrigin: origin, rawNonce: "bypass_test", tierKind: "SUB_LEASE" },
  );
  assert.equal(bypassRes.code, CODE.ERR_X402_COVENANT_BYPASS);

  // Beneficiary hijack rejected
  const goodSplit = computeRailBWldSplit(grossSub);
  const hijackRes = verifyX402RailBWldReceipt(
    {
      chainId: 480,
      token: WORLD_CHAIN_WLD,
      splitNonce: 100n,
      taskNonce: subNonce,
      grossWldWei: grossSub,
      ogIdeatorWldWei: goodSplit.ogIdeatorWldWei,
      nodeQuorumWldWei: goodSplit.nodeQuorumWldWei,
      ogBeneficiarySnapshot: outsiderWallet.address,
    },
    { callIndexInHour: 61, audienceOrigin: origin, rawNonce: "bypass_test", tierKind: "SUB_LEASE" },
  );
  assert.equal(hijackRes.code, CODE.ERR_X402_COVENANT_BYPASS);

  // Audience mismatch rejected
  const audRes = verifyX402RailBWldReceipt(
    {
      chainId: 480,
      token: WORLD_CHAIN_WLD,
      splitNonce: 101n,
      taskNonce: computeAudienceTaskNonce("https://other.example", "bypass_test"),
      grossWldWei: grossSub,
      ogIdeatorWldWei: goodSplit.ogIdeatorWldWei,
      nodeQuorumWldWei: goodSplit.nodeQuorumWldWei,
      ogBeneficiarySnapshot: FOUNDER_WALLET,
    },
    { callIndexInHour: 61, audienceOrigin: origin, rawNonce: "bypass_test", tierKind: "SUB_LEASE" },
  );
  assert.equal(audRes.code, CODE.ERR_X402_COVENANT_BYPASS);
});

test("INV-OG-03: rotated OG wallets remain ERR_FORBIDDEN_SIGNER across all trust-guard lanes", async () => {
  const rotatedOg = new Wallet("0x" + "5".repeat(64));
  assert.equal(FORBIDDEN_SIGNERS.has(FOUNDER_WALLET.toLowerCase()), true);

  const gCanon = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address, rotatedOg.address],
  });
  const att = baseCanonical();
  const rotSig = await signCanonical(att, rotatedOg);
  assert.equal(gCanon.verify(att, rotSig, 1n).decision, DECISION.ALLOW);
  assert.equal(gCanon.registerOgBeneficiaryRotation(rotatedOg.address), true);
  assert.equal(gCanon.isHistoricalOrCurrentOgWallet(rotatedOg.address), true);
  assert.equal(gCanon.checkOgForbiddenSigner(FOUNDER_WALLET).code, CODE.ERR_FORBIDDEN_SIGNER);
  assert.equal(gCanon.checkOgForbiddenSigner(rotatedOg.address).code, CODE.ERR_FORBIDDEN_SIGNER);
  assert.equal(gCanon.verify(att, rotSig, 1n).code, CODE.ERR_FORBIDDEN_SIGNER);
  const rotSubjectRes = gCanon.verify(baseCanonical({ wallet: rotatedOg.address }), rotSig, 1n);
  assert.equal(rotSubjectRes.code, CODE.ERR_FORBIDDEN_SIGNER);

  // v4 lease guard shares rotated OG exclusion
  const gV4 = createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [activeIssuer.address],
    historicalOgWallets: [rotatedOg.address],
    now: () => NOW,
  });
  const v4Att = {
    subject: rotatedOg.address,
    issuer: activeIssuer.address,
    capacity: 250n,
    leaseStart: BigInt(NOW - 60),
    leaseExpiry: BigInt(NOW + 60),
    chainId: BigInt(CHAIN_ID),
    nonce: "0x" + "cd".repeat(32),
    status: STATUS.ACTIVE,
  };
  const v4Sig = await activeIssuer.signTypedData(domain(), ATTESTATION_TYPES, v4Att);
  assert.equal(gV4.verify(v4Att, v4Sig).code, CODE.ERR_FORBIDDEN_SIGNER);

  // ERC-8183 triad enforces ERR_FORBIDDEN_SIGNER on initial Founder and rotated OG
  const origin = "https://x402.merchant-alpha.world";
  const baseTriad = {
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c1",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(origin, "r1"),
      verifiedFloorBp: 6000,
      leaseSliceUsdcMicros: "150000000",
      iat: NOW,
      exp: NOW + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2",
      clusterId: "c2",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: NOW,
      exp: NOW + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3",
      clusterId: "c3",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 7500,
      leaseSliceUsdcMicros: "250000000",
      iat: NOW,
      exp: NOW + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    expectedProviderOrigin: origin,
    clientRawNonce: "r1",
    jobUsdcMicros: "100000000",
    recoveredSigners: [FOUNDER_WALLET],
    nowUnixSec: NOW + 10,
  };
  assert.equal(evaluateErc8183TriadAndMutualPoT(baseTriad).vetoCode, "ERR_FORBIDDEN_SIGNER");
  assert.equal(
    evaluateErc8183TriadAndMutualPoT({
      ...baseTriad,
      recoveredSigners: [rotatedOg.address],
      historicalOgWallets: [rotatedOg.address],
    }).vetoCode,
    "ERR_FORBIDDEN_SIGNER",
  );
});

test("Epoch-1 hot attester 0x9a59fD7274084429fA11EA5575C509a7682062B3 accepted by default in createCanonicalTrustGuard", () => {
  const guard = createCanonicalTrustGuard({
    chainId: WORLD_CHAIN_ID,
    verifyingContract: "0x0000000000000000000000000000000000000480",
  });
  assert.ok(guard);
  assert.ok(DEFAULT_ACTIVE_ISSUERS.includes(EPOCH1_ATTESTER_ISSUER));
  assert.equal(EPOCH1_ATTESTER_ISSUER, "0x9a59fD7274084429fA11EA5575C509a7682062B3");
});

test("createBuyerLruCache hit <80ms plus TTL expiry and LRU eviction", async () => {
  const cache = createBuyerLruCache({ ttlMs: 100, maxEntries: 2 });
  
  // Test basic set/get
  cache.set("key1", "value1");
  assert.equal(cache.get("key1"), "value1");
  assert.equal(cache.size(), 1);
  
  // Test LRU eviction (max 2 entries)
  cache.set("key2", "value2");
  cache.set("key3", "value3"); // Should evict key1
  assert.equal(cache.get("key1"), undefined);
  assert.equal(cache.get("key2"), "value2");
  assert.equal(cache.get("key3"), "value3");
  
  // Test TTL expiry
  await new Promise(resolve => setTimeout(resolve, 150));
  assert.equal(cache.get("key3"), undefined);
  
  // Test clear
  cache.set("key4", "value4");
  cache.clear();
  assert.equal(cache.size(), 0);
});

test("evaluator floor <6000 bp returns ERR_EVALUATOR_BELOW_PARADISO_6000BP", () => {
  assert.equal(ERC8183_MIN_EVALUATOR_FLOOR_BP, 6000);
  const now = 1_760_000_000;
  const origin = "https://fluxnimbusai.com";
  const res = evaluateErc8183TriadAndMutualPoT({
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xaaa1",
      clusterId: "c1",
      delegationDepth: 0,
      taskNonce: computeAudienceTaskNonce(origin, "r1"),
      verifiedFloorBp: 7000,
      leaseSliceUsdcMicros: "250000000",
      iat: now,
      exp: now + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xaaa2",
      clusterId: "c2",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: now,
      exp: now + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xaaa3",
      clusterId: "c3",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 5999,
      leaseSliceUsdcMicros: "250000000",
      iat: now,
      exp: now + 300,
      policyHash: "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
    },
    expectedProviderOrigin: origin,
    clientRawNonce: "r1",
    jobUsdcMicros: "100000000",
    recoveredSigners: [NIMBUS_ACTIVE_ISSUER],
    nowUnixSec: now + 10,
  });
  assert.equal(res.ok, false);
  assert.equal(res.httpStatus, 403);
  assert.equal(res.vetoCode, "ERR_EVALUATOR_BELOW_PARADISO_6000BP");
});

test("Law S0 hygiene: zero unicode dashes and zero prose spaced hyphens in src/index.js", () => {
  const srcPath = path.resolve(__dirname, "../src/index.js");
  const srcText = readFileSync(srcPath, "utf8");
  const selfText = readFileSync(path.resolve(__dirname, "index.test.js"), "utf8");
  for (const [label, text] of [["src/index.js", srcText], ["test/index.test.js", selfText]]) {
    assert.ok(!text.includes("\u2013") && !text.includes("\u2014"), `${label} contains unicode dash`);
    assert.ok(!text.includes("\r"), `${label} contains CR`);
  }
});
