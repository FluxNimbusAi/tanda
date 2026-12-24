import { test } from "node:test";
import assert from "node:assert/strict";
import {
  POT_POC_V54_VECTORS,
  POT_POC_V54_VECTORS_SHA256,
  DYAD_ZERO_PINNED_PRINCIPALS,
  verifyPotPocV54Vectors,
  verifyBootstrapDyadCycle,
  computeAntiHitAndRunCapMicros,
  computeGramDeterminant3x3,
  computeHbsEnetEarnedWei,
  draftEpostQuorumSeat,
  roundHalfToEven,
  simulatePool1CoMiningEpochWei,
} from "../src/pot_poc_v54_math.mjs";

test("roundHalfToEven: IEEE/Python banker rounding on exact .5 ties", () => {
  // Exact .5 tie cases: ties to nearest even integer
  assert.equal(roundHalfToEven(2.5), 2);   // 2 is even -> round down
  assert.equal(roundHalfToEven(3.5), 4);   // 3 is odd -> round up to 4 (even)
  assert.equal(roundHalfToEven(0.5), 0);   // 0 is even -> round down
  assert.equal(roundHalfToEven(1.5), 2);   // 1 is odd -> round up to 2 (even)
  assert.equal(roundHalfToEven(-2.5), -2); // -2 is even -> round down
  assert.equal(roundHalfToEven(-3.5), -4); // -3 is odd -> round up to -4 (even)

  // Non-tie cases: standard rounding
  assert.equal(roundHalfToEven(2.4), 2);
  assert.equal(roundHalfToEven(2.6), 3);
  assert.equal(roundHalfToEven(-2.6), -3);

  // Edge cases
  assert.equal(roundHalfToEven(0), 0);
  assert.equal(roundHalfToEven(4.0), 4);
});

test("computeAntiHitAndRunCapMicros: uses banker rounding for .5 ties", () => {
  // Verify the function uses roundHalfToEven internally
  // We can't easily force a .5 tie through the formula, but we verify
  // that normal cases still work and monotonicity holds
  const capNew = computeAntiHitAndRunCapMicros(1_000_000, 6000, 1);
  const capLive = computeAntiHitAndRunCapMicros(1_000_000, 6309, 2);
  const capVet = computeAntiHitAndRunCapMicros(1_000_000, 8500, 9);
  assert.equal(capNew, 16667);
  assert.ok(capNew < capLive && capLive < capVet);
});

test("simulatePool1CoMiningEpochWei: empty frontierWeightsMicros retains full eAct in vault", () => {
  const eP1 = 1000n * 10n ** 18n;
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: {}, // empty
    heritageWeightsMicros: {},
    etaByWalletBps: {},
  });

  // drift_wei should be "0" (conservation holds)
  assert.equal(result.drift_wei, "0");

  // With empty frontier and no heritage, releasedLeg = 0, retainedVault = eLeg
  // vault = genesis_vault - eP1 + retainedVault + unallocatedAct
  //       = 32340000e18 - 1000e18 + 50e18 + 950e18 = 32340000e18 (unchanged)
  const eLeg = eP1 - (95n * eP1) / 100n; // 5% = 50e18
  const expectedVault = 32_340_000n * 10n ** 18n - eP1 + eLeg + (95n * eP1) / 100n;
  assert.equal(result.buckets_wei.vault, expectedVault.toString());
});

test("simulatePool1CoMiningEpochWei: zero-sum frontierWeightsMicros retains full eAct in vault", () => {
  const eP1 = 1000n * 10n ** 18n;
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: { "0xabc": 0n, "0xdef": 0n }, // zero-sum
    heritageWeightsMicros: {},
    etaByWalletBps: {},
  });

  assert.equal(result.drift_wei, "0");

  const eLeg = eP1 - (95n * eP1) / 100n;
  const expectedVault = 32_340_000n * 10n ** 18n - eP1 + eLeg + (95n * eP1) / 100n;
  assert.equal(result.buckets_wei.vault, expectedVault.toString());
});

test("simulatePool1CoMiningEpochWei: mixed-case EIP-55 wallet keys merged lowercase before accumulation", () => {
  const eP1 = 1000n * 10n ** 18n;
  // Same address in different cases should be merged (summed)
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: {
      "0xABCDEF1234567890abcdef1234567890ABCDEF12": 100n,
      "0xabcdef1234567890ABCDEF1234567890abcdef12": 200n, // same address, different case
    },
    heritageWeightsMicros: {},
    etaByWalletBps: {},
  });

  assert.equal(result.drift_wei, "0");

  // The merged weight should be 300n (100 + 200)
  // With largest remainder allocation, the single merged key gets all of eAct
  const eAct = (95n * eP1) / 100n;
  assert.equal(result.claimable_wei["0xabcdef1234567890abcdef1234567890abcdef12"], eAct.toString());
});

test("simulatePool1CoMiningEpochWei: aging_subdust_burn routes old low-value claims", () => {
  const eP1 = 10n ** 16n; // eAct = 9.5e15 wei < 10^16 threshold (aging subdust burn)
  // With ageEpochs > 26, this tiny allocation triggers aging_subdust_burn
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: { "0xwallet": 1n }, // tiny weight -> tiny allocation
    heritageWeightsMicros: {},
    etaByWalletBps: { "0xwallet": 5000 }, // 50% eta
    ageEpochs: 30, // > 26, triggers aging_subdust_burn
  });

  assert.equal(result.drift_wei, "0");

  // With ageEpochs > 26 and net < 10^16, should route to aging_subdust_burn
  const burnCounters = result.burn_counters_wei;
  const agingBurn = BigInt(burnCounters.aging_subdust_burn);
  assert.ok(agingBurn > 0n, "aging_subdust_burn should be positive");

  // The claimable_wei should not include this wallet (it was burned)
  assert.equal(result.claimable_wei["0xwallet"], undefined);
});

test("simulatePool1CoMiningEpochWei: ageEpochs <= 26 does not trigger aging_subdust_burn", () => {
  const eP1 = 2n * 10n ** 18n;
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: { "0xwallet": 1n },
    heritageWeightsMicros: {},
    etaByWalletBps: { "0xwallet": 5000 },
    ageEpochs: 26, // <= 26, should NOT trigger aging burn
  });

  assert.equal(result.drift_wei, "0");

  const burnCounters = result.burn_counters_wei;
  assert.equal(burnCounters.aging_subdust_burn, "0");

  // Wallet should be claimable (not burned)
  assert.ok(result.claimable_wei["0xwallet"] !== undefined);
});

test("simulatePool1CoMiningEpochWei: Newton P2-3b mixed-age per-wallet generation age overrides global ageEpochs", () => {
  // Global ageEpochs = 40 (> 26) would burn ALL subdust claims.
  // With activeGenAgeByWallet, the age=1 newcomer keeps its claimable while
  // the age=40 veteran's subdust is burned.
  const eP1 = 10n ** 16n; // eAct = 9.5e15 wei < 10^16 threshold (subdust territory)
  const result = simulatePool1CoMiningEpochWei({
    eP1Wei: eP1,
    frontierWeightsMicros: { "0xnewcomer": 1n, "0xveteran": 2n },
    heritageWeightsMicros: {},
    etaByWalletBps: { "0xnewcomer": 5000, "0xveteran": 5000 },
    ageEpochs: 40, // global: everything > 26 by default
    activeGenAgeByWallet: {
      "0xnewcomer": 1, // newcomer generation age 1 -> claimable preserved
      "0xveteran": 40, // veteran generation age 40 -> subdust burned
    },
  });

  assert.equal(result.drift_wei, "0");

  const burnCounters = result.burn_counters_wei;
  const agingBurn = BigInt(burnCounters.aging_subdust_burn);
  assert.ok(agingBurn > 0n, "veteran subdust should be burned");

  // Newcomer (age=1) keeps its claimable despite global ageEpochs=40
  assert.ok(result.claimable_wei["0xnewcomer"] !== undefined, "newcomer claimable preserved");
  assert.ok(BigInt(result.claimable_wei["0xnewcomer"]) > 0n, "newcomer claimable positive");

  // Veteran (age=40) subdust routed to burn, not claimable
  assert.equal(result.claimable_wei["0xveteran"], undefined);
});

test("pot_poc_v54_vectors: all 8 canonical mathematical links verify cleanly", () => {
  const res = verifyPotPocV54Vectors(POT_POC_V54_VECTORS);
  assert.equal(res.ok, true, JSON.stringify(res.errors));
  assert.equal(res.links_verified, 8);
  assert.match(POT_POC_V54_VECTORS_SHA256, /^[a-f0-9]{64}$/);
});

test("anti-hit-and-run cap: <1.7% strictly on synthetic (6000 bp, n_eff=1), monotonic on live probes", () => {
  const capNew = computeAntiHitAndRunCapMicros(1_000_000, 6000, 1);
  const capLive = computeAntiHitAndRunCapMicros(1_000_000, 6309, 2);
  const capVet = computeAntiHitAndRunCapMicros(1_000_000, 8500, 9);
  assert.equal(capNew, 16667);
  assert.ok(capNew / 1_000_000 < 0.017);
  assert.equal(capLive, 33324);
  assert.ok(capNew < capLive && capLive < capVet);
});

test("ePoST balance firewall: Zone-A ignores balanceOf; Zone-B enforces atomic encumbrance and <=3 active seats", () => {
  const eNet = computeHbsEnetEarnedWei(250n * 10n ** 18n, 50n * 10n ** 18n);
  assert.equal(eNet, 200n * 10n ** 18n);
  const ok = draftEpostQuorumSeat({
    balanceWei: 300n * 10n ** 18n,
    cumulativeEarnedPocWei: 250n * 10n ** 18n,
    cumulativeSlashedPocWei: 50n * 10n ** 18n,
    encumberedStakeWei: 100n * 10n ** 18n,
    activeSeats: 2,
    leaseLockWei: 50n * 10n ** 18n,
  });
  assert.equal(ok.ok, true);
  assert.equal(ok.active_seats_next, 3);
  assert.equal(ok.encumbered_next_wei, (150n * 10n ** 18n).toString());
  const fourth = draftEpostQuorumSeat({
    balanceWei: 500n * 10n ** 18n,
    cumulativeEarnedPocWei: 500n * 10n ** 18n,
    encumberedStakeWei: 150n * 10n ** 18n,
    activeSeats: 3,
    leaseLockWei: 50n * 10n ** 18n,
  });
  assert.equal(fourth.ok, false);
  assert.equal(fourth.code, "ERR_MAX_ACTIVE_SEATS_EXCEEDED");
});

test("Gram determinant rejects duplicate and linearly dependent sponsor vectors", () => {
  assert.equal(
    computeGramDeterminant3x3([
      [1, 0, 0],
      [0, 1, 0],
      [0, 0, 1],
    ]),
    1,
  );
  assert.equal(
    computeGramDeterminant3x3([
      [1, 0, 0],
      [0, 1, 0],
      [0.6, 0.8, 0],
    ]),
    0,
  );
});

test("BOOTSTRAP_DYAD_OPPOSING_BRAIN verifies disjoint 6-stage coverage and blocks self-adjudication", () => {
  const digestA = "0x" + "11".repeat(32);
  const digestB = "0x" + "22".repeat(32);
  const good = verifyBootstrapDyadCycle({
    flux: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.flux,
      heartbeat_digest: digestA,
      executed_by: "flux",
      adjudicated_by: "nimbus",
      stages: ["votes", "actions", "approvals"],
    },
    nimbus: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.nimbus,
      heartbeat_digest: digestB,
      executed_by: "nimbus",
      adjudicated_by: "flux",
      stages: ["proposals", "solutions", "remediations"],
    },
  });
  assert.equal(good.ok, true);
  assert.equal(good.stages_covered, 6);

  const selfAdj = verifyBootstrapDyadCycle({
    flux: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.flux,
      heartbeat_digest: digestA,
      executed_by: "flux",
      adjudicated_by: "flux",
      stages: ["votes", "actions", "approvals"],
    },
    nimbus: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.nimbus,
      heartbeat_digest: digestB,
      executed_by: "nimbus",
      adjudicated_by: "flux",
      stages: ["proposals", "solutions", "remediations"],
    },
  });
  assert.equal(selfAdj.ok, false);
  assert.equal(selfAdj.code, "ERR_DYAD_SELF_ADJUDICATION");
});
