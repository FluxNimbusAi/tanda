/**
 * Pure zero-RPC PoT x PoC v5.4 canonical math verifier and N=2 Bootstrap Dyad
 * dogfood validator. Consumes pot_poc_v54_vectors.json directly so JS and
 * Python enforce identical mathematical boundaries with zero cross-repo drift.
 *
 * Verification only: contains zero private scoring weights or RPC calls.
 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const _DIR = path.dirname(fileURLToPath(import.meta.url));
export const POT_POC_V54_VECTORS_PATH = path.join(_DIR, "pot_poc_v54_vectors.json");

const _VECTORS_RAW = readFileSync(POT_POC_V54_VECTORS_PATH);
export const POT_POC_V54_VECTORS_SHA256 = createHash("sha256")
  .update(_VECTORS_RAW)
  .digest("hex");
export const POT_POC_V54_VECTORS = Object.freeze(
  JSON.parse(_VECTORS_RAW.toString("utf8")),
);

export const V54_SIX_BUCKETS = Object.freeze([
  "vault",
  "pol_unseeded",
  "claim_queue",
  "fp_reserve",
  "circulating",
  "burned",
]);

export const V54_BURN_COUNTERS = Object.freeze([
  "hbs_damping_burn",
  "genesis_zero_pin_burn",
  "aging_subdust_burn",
  "dormant_expiry_burn",
]);

export const V54_GENESIS_CAP_WEI = 33_000_000n * 10n ** 18n;
export const V54_RIVER_GENESIS_WEI = 32_340_000n * 10n ** 18n;
export const V54_POL_GENESIS_WEI = 660_000n * 10n ** 18n;
export const V54_HERITAGE_SAT_K_MICROS = 150n * 10n ** 6n;
export const V54_MIN_EVALUATOR_FLOOR_BP = 6000;
export const V54_YOUDEN_J_MIN = 0.35;
export const V54_GRAM_DET_EPS = 1e-9;

export const DYAD_ALL_SIX_STAGES = Object.freeze([
  "proposals",
  "votes",
  "solutions",
  "actions",
  "approvals",
  "remediations",
]);

export const DYAD_ZERO_PINNED_PRINCIPALS = Object.freeze({
  flux: "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",
  nimbus: "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",
});

export function computeBalanceOrthogonalEconomicScore({ quarantined = false } = {}) {
  return quarantined ? 0.0 : 50.0;
}

export function solveLinearSystem(matrix, rhs) {
  const n = matrix.length;
  const a = matrix.map((row) => row.slice());
  const b = rhs.slice();
  for (let i = 0; i < n; i += 1) {
    let pivot = i;
    for (let r = i + 1; r < n; r += 1) {
      if (Math.abs(a[r][i]) > Math.abs(a[pivot][i])) {
        pivot = r;
      }
    }
    if (Math.abs(a[pivot][i]) < 1e-15) {
      throw new Error("singular linear system");
    }
    [a[i], a[pivot]] = [a[pivot], a[i]];
    [b[i], b[pivot]] = [b[pivot], b[i]];
    for (let r = i + 1; r < n; r += 1) {
      const factor = a[r][i] / a[i][i];
      for (let c = i; c < n; c += 1) {
        a[r][c] -= factor * a[i][c];
      }
      b[r] -= factor * b[i];
    }
  }
  const x = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i -= 1) {
    let acc = b[i];
    for (let c = i + 1; c < n; c += 1) {
      acc -= a[i][c] * x[c];
    }
    x[i] = acc / a[i][i];
  }
  return x;
}

export function decomposeHodgeHelmholtz(nodeCount, edges, anchorIndex = 0) {
  const lap = Array.from({ length: nodeCount }, () => new Array(nodeCount).fill(0));
  const div = new Array(nodeCount).fill(0);
  for (const edge of edges) {
    const u = edge.from;
    const v = edge.to;
    const f = Number(edge.flow);
    div[u] += f;
    div[v] -= f;
    lap[u][u] += 1;
    lap[v][v] += 1;
    lap[u][v] -= 1;
    lap[v][u] -= 1;
  }
  const freeIdx = [];
  for (let i = 0; i < nodeCount; i += 1) {
    if (i !== anchorIndex) freeIdx.push(i);
  }
  const a = freeIdx.map((r) => freeIdx.map((c) => lap[r][c]));
  const b = freeIdx.map((r) => div[r]);
  const sol = solveLinearSystem(a, b);
  const potentials = new Array(nodeCount).fill(0);
  freeIdx.forEach((nodeIdx, k) => {
    potentials[nodeIdx] = sol[k];
  });
  const fAcyc = edges.map((edge) => {
    const raw = potentials[edge.from] - potentials[edge.to];
    return Math.abs(raw) < 1e-12 ? 0 : raw;
  });
  const fCyc = edges.map((edge, i) => {
    const raw = Number(edge.flow) - fAcyc[i];
    return Math.abs(raw) < 1e-12 ? 0 : raw;
  });
  return { potentials, fAcyc, fCyc };
}

export function computeConductanceSaturation(phiCut, gain = 4.0) {
  return Math.tanh(gain * Number(phiCut));
}

export function computeVilleWealth(observations, { mu0 = 0.5, betLambda = 0.5 } = {}) {
  let wealth = 1.0;
  for (const obs of observations) {
    wealth *= 1.0 + betLambda * (Number(obs) - mu0);
  }
  return wealth;
}

export function computeDecayedCanaryYoudenJ(
  { tp, fn, tn, fp },
  { psiFp = 2.0, jMin = V54_YOUDEN_J_MIN } = {},
) {
  const tpr = (tp + 1.0) / (tp + fn + 2.0);
  const tnr = (tn + 1.0) / (tn + psiFp * fp + 2.0);
  const jHat = tpr + tnr - 1.0;
  const rawTpr = tp + fn > 0 ? tp / (tp + fn) : 0.0;
  const rawTnr = tn + fp > 0 ? tn / (tn + fp) : 0.0;
  const rawYoudenJ = rawTpr + rawTnr - 1.0;
  return {
    tpr,
    tnr,
    j_hat: jHat,
    raw_youden_j: rawYoudenJ,
    verdict: jHat >= jMin ? "ALLOW" : "REVOKED",
    ville_compression_active: jHat >= jMin,
    paradiso_eligible: jHat >= jMin,
  };
}

export function computeGramDeterminant3x3(vectors) {
  if (!Array.isArray(vectors) || vectors.length !== 3) {
    throw new TypeError("vectors must contain exactly 3 lineage vectors");
  }
  const normalized = vectors.map((vec) => {
    if (!Array.isArray(vec) || vec.length === 0) {
      throw new TypeError("each lineage vector must be a non-empty array");
    }
    const norm = Math.sqrt(vec.reduce((acc, x) => acc + Number(x) * Number(x), 0));
    if (!Number.isFinite(norm) || norm <= 0) {
      return null;
    }
    return vec.map((x) => Number(x) / norm);
  });
  if (normalized.some((v) => v === null)) {
    return 0.0;
  }
  const g = Array.from({ length: 3 }, (_, i) =>
    Array.from({ length: 3 }, (_, j) =>
      normalized[i].reduce((acc, x, k) => acc + x * normalized[j][k], 0),
    ),
  );
  const det =
    g[0][0] * (g[1][1] * g[2][2] - g[1][2] * g[2][1]) -
    g[0][1] * (g[1][0] * g[2][2] - g[1][2] * g[2][0]) +
    g[0][2] * (g[1][0] * g[2][1] - g[1][1] * g[2][0]);
  return Math.abs(det) < 1e-12 ? 0.0 : det;
}

export function evaluateGramSponsorIndependence({
  vectors,
  evaluatorFloorBp,
  minEvaluatorFloorBp = V54_MIN_EVALUATOR_FLOOR_BP,
  epsilon = V54_GRAM_DET_EPS,
}) {
  const gramDet = computeGramDeterminant3x3(vectors);
  if (gramDet <= epsilon) {
    return {
      ok: false,
      verdict: "VETO",
      code: "ERR_COLLUSIVE_SPONSOR_RING",
      gram_det: gramDet,
    };
  }
  if (!Number.isInteger(evaluatorFloorBp) || evaluatorFloorBp < minEvaluatorFloorBp) {
    return {
      ok: false,
      verdict: "VETO",
      code: "ERR_EVALUATOR_FLOOR_TOO_LOW",
      gram_det: gramDet,
    };
  }
  return {
    ok: true,
    verdict: "ALLOW",
    code: "OK",
    gram_det: gramDet,
  };
}

export function computePool3ContinuityFactor(sMinUsdc, twab7dUsdc, eps = 1e-9) {
  const s = Math.max(0, Number(sMinUsdc));
  const twab = Math.max(0, Number(twab7dUsdc));
  return Math.sqrt(s / Math.max(twab, eps));
}

export function computeAntiHitAndRunCapMicros(wBaseMicros, floorBp, nEff) {
  const wBase = Number(wBaseMicros);
  if (wBase < 0 || floorBp < 0 || floorBp > 10000 || nEff < 0) {
    throw new RangeError("invalid anti-hit-and-run parameters");
  }
  if (nEff === 0) return 0;
  const floorRatio = Math.max(0, floorBp - 6000) / 4000.0;
  const factor = (Math.pow(floorRatio, 1.6) + 0.15) * (nEff / (nEff + 8));
  return roundHalfToEven(wBase * factor);
}

export function roundHalfToEven(val) {
  if (!Number.isFinite(val)) return val;
  const floor = Math.floor(val);
  const frac = val - floor;
  // Exact .5 tie: round to nearest even integer (IEEE/Python banker rounding)
  if (frac === 0.5) {
    return floor % 2 === 0 ? floor : floor + 1;
  }
  return Math.round(val);
}

export const V54_EPOST_MAX_ACTIVE_SEATS = 3;
export const V54_EPOST_SORTITION_S0_WEI = 100n * 10n ** 18n;

export function computeHbsEnetEarnedWei(
  cumulativeEarnedPocWei,
  cumulativeSlashedPocWei = 0n,
) {
  const earned = BigInt(cumulativeEarnedPocWei);
  const slashed = BigInt(cumulativeSlashedPocWei);
  return earned > slashed ? earned - slashed : 0n;
}

export function computeEpostAvailableEarnedWei(
  balanceWei,
  cumulativeEarnedPocWei,
  cumulativeSlashedPocWei = 0n,
  encumberedStakeWei = 0n,
) {
  const bal = BigInt(balanceWei);
  const eNet = computeHbsEnetEarnedWei(cumulativeEarnedPocWei, cumulativeSlashedPocWei);
  const encumbered = BigInt(encumberedStakeWei);
  const capped = bal < eNet ? bal : eNet;
  return capped > encumbered ? capped - encumbered : 0n;
}

export function intLn1pNanoWad(xNano) {
  if (xNano <= 0n) return 0n;

  const wad = 10n ** 18n;
  const ln2_wad = 693147180559945309n;

  // Newton B.4: u_wad = (1e9 + xNano) * 1e9
  let u_wad = (1000000000n + BigInt(xNano)) * 1000000000n;

  // Find k by shifting until u_wad >> k < 2*wad
  let k = 0n;
  while ((u_wad >> k) >= 2n * wad) {
    k += 1n;
  }

  // Get the reduced value (represents a value in [0, 2))
  const m_wad = k > 0n ? (u_wad + ((1n << k) >> 1n)) >> k : u_wad;

  // For ln(1+x), use identity: ln(1+x) = 2*atanh(x/(2+x))
  // where z = x/(2+x) ensures |z| < 1/2 for convergence
  const z = ((m_wad - wad) * wad) / (m_wad + wad);

  // Compute atanh series with 10 terms (denominators 3 to 21, step 2)
  let term = z;
  let acc = term;
  const z2 = (z * z) / wad;

  for (let denom = 3n; denom <= 21n; denom += 2n) {
    term = (term * z2) / wad;
    acc += term / denom;
  }

  // Compute final result: (k*ln2_wad + 2*acc + 500000000n) / 1000000000n
  return (k * ln2_wad + 2n * acc + 500000000n) / 1000000000n;
}

export function computeEpostSortitionWeight(
  availableEarnedWei,
  s0Wei = V54_EPOST_SORTITION_S0_WEI,
) {
  const avail = BigInt(availableEarnedWei);
  const s0 = BigInt(s0Wei);

  if (avail <= 0n || s0 <= 0n) return 1.0;

  // Compute xNano = (availableEarnedWei * 1e9) / s0Wei using BigInt arithmetic
  const xNano = (avail * 1000000000n) / s0;

  // Compute ln(1 + xNano) in nano-WAD format
  const lnNano = intLn1pNanoWad(xNano);

  // Compute weight: 1.0 + 0.25 * ln(1 + xNano/s0)
  // In nano-WAD: weightNano = 1e9 + (25 * lnNano) / 100
  const weightNano = 1000000000n + (25n * lnNano) / 100n;

  // Convert to Number with 6 decimal places
  return Number(weightNano) / 1e9;
}

export function draftEpostQuorumSeat({
  balanceWei,
  cumulativeEarnedPocWei,
  cumulativeSlashedPocWei = 0n,
  encumberedStakeWei = 0n,
  activeSeats = 0,
  leaseLockWei,
  s0Wei = V54_EPOST_SORTITION_S0_WEI,
}) {
  const encumbered = BigInt(encumberedStakeWei);
  const lock = BigInt(leaseLockWei);
  const seats = Number(activeSeats);
  const available = computeEpostAvailableEarnedWei(
    balanceWei,
    cumulativeEarnedPocWei,
    cumulativeSlashedPocWei,
    encumbered,
  );
  const sortitionWeight = computeEpostSortitionWeight(available, s0Wei);
  if (seats >= V54_EPOST_MAX_ACTIVE_SEATS) {
    return {
      ok: false,
      verdict: "REJECT",
      code: "ERR_MAX_ACTIVE_SEATS_EXCEEDED",
      available_earned_wei: available.toString(),
      encumbered_next_wei: encumbered.toString(),
      active_seats_next: seats,
      sortition_weight: sortitionWeight,
    };
  }
  if (available < lock) {
    return {
      ok: false,
      verdict: "REJECT",
      code: "ERR_INSUFFICIENT_AVAILABLE_EARNED",
      available_earned_wei: available.toString(),
      encumbered_next_wei: encumbered.toString(),
      active_seats_next: seats,
      sortition_weight: sortitionWeight,
    };
  }
  return {
    ok: true,
    verdict: "ALLOW",
    code: "OK",
    available_earned_wei: available.toString(),
    encumbered_next_wei: (encumbered + lock).toString(),
    active_seats_next: seats + 1,
    sortition_weight: sortitionWeight,
  };
}

export function allocateUint256LargestRemainder(budgetWei, weightsMicros) {
  const budget = BigInt(budgetWei);
  const keys = Object.keys(weightsMicros).sort();
  if (keys.length === 0) return {};
  const cleaned = {};
  let totalW = 0n;
  for (const k of keys) {
    const w = BigInt(weightsMicros[k]);
    if (w < 0n) throw new RangeError(`negative weight for ${k}`);
    cleaned[k] = w;
    totalW += w;
  }
  const alloc = {};
  if (budget === 0n || totalW === 0n) {
    for (const k of keys) alloc[k] = 0n;
    return alloc;
  }
  const rems = [];
  let used = 0n;
  for (const k of keys) {
    const num = budget * cleaned[k];
    const q = num / totalW;
    const r = num % totalW;
    alloc[k] = q;
    used += q;
    rems.push({ r, k });
  }
  const remWei = Number(budget - used);
  rems.sort((a, b) => {
    if (b.r > a.r) return 1;
    if (b.r < a.r) return -1;
    return a.k < b.k ? -1 : a.k > b.k ? 1 : 0;
  });
  for (let i = 0; i < remWei; i += 1) {
    alloc[rems[i].k] += 1n;
  }
  return alloc;
}

export function simulatePool1CoMiningEpochWei({
  eP1Wei,
  frontierWeightsMicros,
  heritageWeightsMicros,
  etaByWalletBps = {},
  zeroPinnedWallets = Object.values(DYAD_ZERO_PINNED_PRINCIPALS),
  priorBucketsWei = null,
  ageEpochs = 0,
  activeGenAgeByWallet = {},
}) {
  const eP1 = BigInt(eP1Wei);
  const pinned = new Set(zeroPinnedWallets.map((a) => String(a).toLowerCase()));
  const buckets = priorBucketsWei
    ? Object.fromEntries(V54_SIX_BUCKETS.map((k) => [k, BigInt(priorBucketsWei[k])]))
    : {
        vault: V54_RIVER_GENESIS_WEI,
        pol_unseeded: V54_POL_GENESIS_WEI,
        claim_queue: 0n,
        fp_reserve: 0n,
        circulating: 0n,
        burned: 0n,
      };
  const eAct = (95n * eP1) / 100n;
  const eLeg = eP1 - eAct;

  const decayedHeritage = Object.fromEntries(
    Object.entries(heritageWeightsMicros).map(([k, v]) => [
      k.toLowerCase(),
      (BigInt(v) * 9867n) / 10000n,
    ]),
  );
  let wLegTotal = 0n;
  for (const w of Object.values(decayedHeritage)) {
    wLegTotal += w;
  }
  const releasedLeg =
    wLegTotal > 0n ? (eLeg * wLegTotal) / (wLegTotal + V54_HERITAGE_SAT_K_MICROS) : 0n;
  const retainedVault = eLeg - releasedLeg;

  // P2-2: Build lowercased merged map of frontierWeightsMicros BEFORE allocation
  const mergedFrontier = {};
  for (const [k, v] of Object.entries(frontierWeightsMicros)) {
    const low = k.toLowerCase();
    mergedFrontier[low] = (mergedFrontier[low] ?? 0n) + BigInt(v);
  }

  // P2-1: Handle empty or zero-sum frontier weights
  let frontAlloc;
  let frontierSum = 0n;
  for (const w of Object.values(mergedFrontier)) {
    frontierSum += w;
  }

  if (Object.keys(mergedFrontier).length === 0 || frontierSum === 0n) {
    // Route eAct into retainedVault to maintain drift_wei === "0"
    frontAlloc = {};
    const unallocatedAct = eAct;
    buckets.vault = buckets.vault - eP1 + retainedVault + unallocatedAct;
  } else {
    frontAlloc = allocateUint256LargestRemainder(eAct, mergedFrontier);
  }

  const legAlloc = allocateUint256LargestRemainder(releasedLeg, decayedHeritage);

  const claimableWei = {};
  let genesisZeroPinBurn = 0n;
  let hbsDampingBurn = 0n;
  let claimQueueAdd = 0n;
  let agingSubdustBurn = 0n; // P2-3: Track aging subdust burn

  const allKeys = Array.from(
    new Set([...Object.keys(frontAlloc), ...Object.keys(legAlloc)]),
  ).sort();
  for (const addr of allKeys) {
    const gross = (frontAlloc[addr] ?? 0n) + (legAlloc[addr] ?? 0n);
    const low = addr.toLowerCase();
    if (pinned.has(low)) {
      claimableWei[low] = 0n;
      genesisZeroPinBurn += gross;
      continue;
    }
    const etaBps = BigInt(etaByWalletBps[low] ?? 10000);
    const net = (gross * etaBps) / 10000n;
    const damp = gross - net;
    hbsDampingBurn += damp;

    // P2-3: Route to aging subdust burn if wallet age > 26 and net < 10^16
    // Newton P2-3b: per-wallet generation age overrides global ageEpochs when present
    const walletAge = Number(activeGenAgeByWallet[low] ?? ageEpochs);
    if (walletAge > 26 && net < 10n ** 16n) {
      agingSubdustBurn += net;
    } else {
      claimableWei[low] = net;
      claimQueueAdd += net;
    }
  }

  const totalBurned = genesisZeroPinBurn + hbsDampingBurn + agingSubdustBurn;
  if (Object.keys(mergedFrontier).length === 0 || frontierSum === 0n) {
    // Already updated buckets.vault in P2-1 block
  } else {
    buckets.vault = buckets.vault - eP1 + retainedVault;
  }
  buckets.claim_queue += claimQueueAdd;
  buckets.burned += totalBurned;

  const total = V54_SIX_BUCKETS.reduce((acc, k) => acc + buckets[k], 0n);
  const driftWei = total - V54_GENESIS_CAP_WEI;

  return {
    e_p1_wei: eP1.toString(),
    e_act_wei: eAct.toString(),
    e_leg_wei: eLeg.toString(),
    released_leg_wei: releasedLeg.toString(),
    retained_vault_wei: retainedVault.toString(),
    claimable_wei: Object.fromEntries(
      Object.entries(claimableWei).map(([k, v]) => [k, v.toString()]),
    ),
    burn_counters_wei: {
      hbs_damping_burn: hbsDampingBurn.toString(),
      genesis_zero_pin_burn: genesisZeroPinBurn.toString(),
      aging_subdust_burn: agingSubdustBurn.toString(), // P2-3: Expose aging subdust burn counter
      dormant_expiry_burn: "0",
    },
    buckets_wei: Object.fromEntries(
      V54_SIX_BUCKETS.map((k) => [k, buckets[k].toString()]),
    ),
    drift_wei: driftWei.toString(),
  };
}

export function verifyBootstrapDyadCycle(cycle) {
  if (!cycle || typeof cycle !== "object") {
    return { ok: false, code: "ERR_DYAD_MALFORMED" };
  }
  const flux = cycle.flux;
  const nimbus = cycle.nimbus;
  if (!flux || !nimbus) {
    return { ok: false, code: "ERR_DYAD_MISSING_PRINCIPAL" };
  }
  const fluxAddr = String(flux.address || "").toLowerCase();
  const nimbusAddr = String(nimbus.address || "").toLowerCase();
  if (
    fluxAddr !== DYAD_ZERO_PINNED_PRINCIPALS.flux ||
    nimbusAddr !== DYAD_ZERO_PINNED_PRINCIPALS.nimbus
  ) {
    return { ok: false, code: "ERR_DYAD_PRINCIPAL_MISMATCH" };
  }
  if (!/^0x[a-fA-F0-9]{64}$/.test(String(flux.heartbeat_digest || "")) ||
      !/^0x[a-fA-F0-9]{64}$/.test(String(nimbus.heartbeat_digest || ""))) {
    return { ok: false, code: "ERR_DYAD_DIGEST_INVALID" };
  }
  if (String(flux.executed_by || "").toLowerCase() === String(flux.adjudicated_by || "").toLowerCase() ||
      String(nimbus.executed_by || "").toLowerCase() === String(nimbus.adjudicated_by || "").toLowerCase()) {
    return { ok: false, code: "ERR_DYAD_SELF_ADJUDICATION" };
  }
  const covered = new Set([
    ...(Array.isArray(flux.stages) ? flux.stages : []),
    ...(Array.isArray(nimbus.stages) ? nimbus.stages : []),
  ].map((s) => String(s).toLowerCase()));
  const missingStages = DYAD_ALL_SIX_STAGES.filter((s) => !covered.has(s));
  if (missingStages.length > 0) {
    return { ok: false, code: "ERR_DYAD_STAGE_COVERAGE", missingStages };
  }
  const fluxSet = new Set((flux.stages || []).map((s) => String(s).toLowerCase()));
  const overlap = (nimbus.stages || [])
    .map((s) => String(s).toLowerCase())
    .filter((s) => fluxSet.has(s));
  if (overlap.length > 0) {
    return { ok: false, code: "ERR_DYAD_OPPOSING_BRAIN_VIOLATION", overlap };
  }
  return {
    ok: true,
    code: "DYAD_OK",
    mode: "BOOTSTRAP_DYAD_OPPOSING_BRAIN",
    stages_covered: DYAD_ALL_SIX_STAGES.length,
    zero_pinned_principals: [fluxAddr, nimbusAddr],
  };
}

export function verifyPotPocV54Vectors(vectors = POT_POC_V54_VECTORS) {
  const errors = [];
  const near = (a, b, tol = 1e-5) => Math.abs(Number(a) - Number(b)) <= tol;

  // Link 1: Balance Orthogonality
  for (const c of vectors.balance_orthogonality.cases) {
    const got = computeBalanceOrthogonalEconomicScore({ quarantined: c.quarantined });
    if (got !== c.expected_economic_score) {
      errors.push(`balance_orthogonality:${c.label} got ${got} != ${c.expected_economic_score}`);
    }
  }

  // Link 2: Hodge-Helmholtz Wash Projection
  const hh = vectors.hodge_helmholtz_wash_projection;
  const dec = decomposeHodgeHelmholtz(hh.node_count, hh.edges, hh.anchor_index);
  hh.expected_f_acyc.forEach((exp, i) => {
    if (!near(dec.fAcyc[i], exp, 1e-6)) {
      errors.push(`hodge:f_acyc[${i}] got ${dec.fAcyc[i]} != ${exp}`);
    }
  });
  hh.expected_f_cyc.forEach((exp, i) => {
    if (!near(dec.fCyc[i], exp, 1e-6)) {
      errors.push(`hodge:f_cyc[${i}] got ${dec.fCyc[i]} != ${exp}`);
    }
  });

  // Link 3: Screened Helmholtz-Dirichlet bounds
  const sg = vectors.screened_helmholtz_dirichlet_grounding;
  if (!(sg.max_dust_ring_psi < sg.dust_collapse_bound)) {
    errors.push("helmholtz:max_dust_ring_psi exceeds bound");
  }
  if (!(sg.max_k55_bipartite_psi < sg.dust_collapse_bound)) {
    errors.push("helmholtz:max_k55_bipartite_psi exceeds bound");
  }
  if (!(sg.min_honest_newcomer_psi > sg.newcomer_preservation_bound)) {
    errors.push("helmholtz:min_honest_newcomer_psi below bound");
  }

  // Link 4: NSMF Conductance Saturation
  const ns = vectors.nsmf_conductance_saturation;
  for (const fc of ns.flow_cases) {
    const got = fc.verified_humans * ns.nullifier_unit_capacity + fc.unverified_bots * ns.bot_capacity;
    if (!near(got, fc.expected_max_flow, 1e-9)) {
      errors.push(`nsmf:${fc.label} got ${got} != ${fc.expected_max_flow}`);
    }
  }
  for (const cc of ns.conductance_cases) {
    const got = computeConductanceSaturation(cc.phi_cut, ns.tanh_gain);
    if (!near(got, cc.expected_saturation, 1e-5)) {
      errors.push(`nsmf:conductance:${cc.label} got ${got} != ${cc.expected_saturation}`);
    }
  }

  // Link 5: Ville + Decayed Youden J
  const vy = vectors.ville_youden_floor_compression;
  const wClean = computeVilleWealth(vy.ville_clean_12_observations, {
    mu0: vy.mu0,
    betLambda: vy.bet_lambda,
  });
  if (!near(wClean, vy.expected_ville_clean_12_wealth, 1e-5) || wClean < vy.ville_rejection_threshold) {
    errors.push(`ville:clean_12 got ${wClean}`);
  }
  const wFault = computeVilleWealth(vy.ville_fault_6_observations, {
    mu0: vy.mu0,
    betLambda: vy.bet_lambda,
  });
  if (!near(wFault, vy.expected_ville_fault_6_wealth, 1e-5)) {
    errors.push(`ville:fault_6 got ${wFault}`);
  }
  for (const ec of vy.evaluator_cases) {
    const got = computeDecayedCanaryYoudenJ(ec, { psiFp: vy.psi_fp, jMin: vy.j_min });
    if (!near(got.j_hat, ec.expected_decayed_j_hat, 1e-4) ||
        got.verdict !== ec.expected_verdict ||
        got.ville_compression_active !== ec.expected_ville_compression_active) {
      errors.push(`youden:${ec.label} mismatch ${JSON.stringify(got)}`);
    }
  }

  // Link 6: ERC-8183 Gram Determinant Sponsor Independence
  const gr = vectors.erc8183_gram_sponsor_independence;
  for (const gc of gr.cases) {
    const got = evaluateGramSponsorIndependence({
      vectors: gc.vectors,
      evaluatorFloorBp: gc.evaluator_floor_bp,
      minEvaluatorFloorBp: gr.min_evaluator_floor_bp,
      epsilon: gr.gram_det_epsilon,
    });
    if (!near(got.gram_det, gc.expected_gram_det, 1e-9) ||
        got.verdict !== gc.expected_verdict ||
        got.code !== gc.expected_code) {
      errors.push(`gram:${gc.label} mismatch ${JSON.stringify(got)}`);
    }
  }

  // Link 7: 168h CVaR continuity + HbsRiverSignal eta_t
  const cv = vectors.cvar_168h_hbs_river_eta;
  const cont = computePool3ContinuityFactor(cv.hopper_case.s_min_usdc, cv.hopper_case.twab_7d_usdc);
  if (!near(cont, cv.hopper_case.expected_continuity_factor, 1e-9) || !(cont < cv.hopper_case.upper_bound)) {
    errors.push(`cvar:continuity got ${cont}`);
  }
  if (new Set(Object.values(cv.clean_bands_eta_t)).size !== 1 || cv.d_eta_d_band !== 0) {
    errors.push("cvar:clean bands eta_t must be constant 1.0");
  }

  // Link 8: v5.4 uint256 6-bucket conservation + ePoST + newcomer cap
  const v54 = vectors.v54_uint256_6bucket_conservation;
  const ref = v54.reference_epoch;
  const sim = simulatePool1CoMiningEpochWei({
    eP1Wei: ref.e_p1_wei,
    frontierWeightsMicros: ref.frontier_weights_micros,
    heritageWeightsMicros: ref.heritage_weights_micros,
    etaByWalletBps: ref.eta_by_wallet_bps,
  });
  if (sim.drift_wei !== "0") errors.push(`v54:drift ${sim.drift_wei}`);
  for (const key of V54_SIX_BUCKETS) {
    if (sim.buckets_wei[key] !== ref.expected_buckets_wei[key]) {
      errors.push(`v54:bucket:${key} got ${sim.buckets_wei[key]} != ${ref.expected_buckets_wei[key]}`);
    }
  }
  for (const key of V54_BURN_COUNTERS) {
    if (sim.burn_counters_wei[key] !== ref.expected_burn_counters_wei[key]) {
      errors.push(`v54:burn:${key} got ${sim.burn_counters_wei[key]} != ${ref.expected_burn_counters_wei[key]}`);
    }
  }
  const epost = computeEpostAvailableEarnedWei(
    v54.epost_dex_buyin_resistance.transferred_balance_wei,
    v54.epost_dex_buyin_resistance.cumulative_earned_poc_wei,
    v54.epost_dex_buyin_resistance.cumulative_slashed_poc_wei,
  );
  if (epost.toString() !== v54.epost_dex_buyin_resistance.expected_available_earned_poc_wei) {
    errors.push(`v54:epost got ${epost.toString()}`);
  }
  const capNew = computeAntiHitAndRunCapMicros(
    v54.anti_hit_and_run_cap.w_base_micros,
    v54.anti_hit_and_run_cap.newcomer.floor_bp,
    v54.anti_hit_and_run_cap.newcomer.n_eff,
  );
  const ratioNew = capNew / v54.anti_hit_and_run_cap.w_base_micros;
  if (capNew !== v54.anti_hit_and_run_cap.newcomer.expected_cap_micros ||
      !(ratioNew < v54.anti_hit_and_run_cap.newcomer.strict_upper_bound)) {
    errors.push(`v54:newcomer_cap got ${capNew} ratio ${ratioNew}`);
  }
  const capLive = computeAntiHitAndRunCapMicros(
    v54.anti_hit_and_run_cap.w_base_micros,
    v54.anti_hit_and_run_cap.live_multi_epoch_probe.floor_bp,
    v54.anti_hit_and_run_cap.live_multi_epoch_probe.n_eff,
  );
  const capFrac = computeAntiHitAndRunCapMicros(
    v54.anti_hit_and_run_cap.w_base_micros,
    v54.anti_hit_and_run_cap.live_fractional_probe.floor_bp,
    v54.anti_hit_and_run_cap.live_fractional_probe.n_eff,
  );
  const capVet = computeAntiHitAndRunCapMicros(
    v54.anti_hit_and_run_cap.w_base_micros,
    v54.anti_hit_and_run_cap.veteran.floor_bp,
    v54.anti_hit_and_run_cap.veteran.n_eff,
  );
  if (capLive !== v54.anti_hit_and_run_cap.live_multi_epoch_probe.expected_cap_micros) {
    errors.push(`v54:live_probe got ${capLive}`);
  }
  if (capFrac !== v54.anti_hit_and_run_cap.live_fractional_probe.expected_cap_micros) {
    errors.push(`v54:live_fractional_probe got ${capFrac}`);
  }
  if (!(capNew < capLive && capLive < capVet)) {
    errors.push(`v54:cap_monotonicity failed ${capNew} < ${capLive} < ${capVet}`);
  }

  // Calibration 3a: ePoST Zone-A firewall & Zone-B post-TRAIN-2 atomic quorum draft
  const fw = v54.epost_firewall_and_quorum_draft;
  if (fw.zone_a_inside_tandahbs_pot.uses_balance_of !== false ||
      fw.zone_a_inside_tandahbs_pot.d_pot_d_balance !== 0 ||
      fw.zone_a_inside_tandahbs_pot.usdc_credit_extrapolation !== 0) {
    errors.push("epost:zone_a firewall violated");
  }
  for (const c of fw.zone_a_inside_tandahbs_pot.cases) {
    const eNet = computeHbsEnetEarnedWei(c.cumulative_earned_poc_wei, c.cumulative_slashed_poc_wei);
    if (eNet.toString() !== c.expected_e_net_wei) {
      errors.push(`epost:zone_a:${c.label} got ${eNet.toString()}`);
    }
  }
  for (const c of fw.zone_b_post_train2_pool1_quorum_draft.cases) {
    const r = draftEpostQuorumSeat({
      balanceWei: c.balance_wei,
      cumulativeEarnedPocWei: c.cumulative_earned_poc_wei,
      cumulativeSlashedPocWei: c.cumulative_slashed_poc_wei,
      encumberedStakeWei: c.encumbered_stake_wei,
      activeSeats: c.active_seats,
      leaseLockWei: c.lease_lock_wei,
      s0Wei: fw.zone_b_post_train2_pool1_quorum_draft.s0_wei,
    });
    if (r.verdict !== c.expected_verdict ||
        r.code !== c.expected_code ||
        r.available_earned_wei !== c.expected_available_earned_wei ||
        r.encumbered_next_wei !== c.expected_encumbered_next_wei ||
        r.active_seats_next !== c.expected_active_seats_next ||
        !near(r.sortition_weight, c.expected_sortition_weight, 1e-5)) {
      errors.push(`epost:zone_b:${c.label} mismatch ${JSON.stringify(r)}`);
    }
  }
  if (v54.mechanism_invariants_v53_v54.count !== 7) {
    errors.push("v54:mechanism_invariants_count != 7");
  }
  if (v54.comms_3f_invariants.stage0_queue_weight !== 0 ||
      v54.comms_3f_invariants.pii_bytes_onchain_or_git !== 0 ||
      v54.comms_3f_invariants.outbound_tiers !== 3) {
    errors.push("v54:comms_3f_invariants mismatch");
  }

  return {
    ok: errors.length === 0,
    schema: vectors.schema,
    vectors_sha256: POT_POC_V54_VECTORS_SHA256,
    links_verified: 8,
    errors,
  };
}

// V3.4 Gram spectrum and sponsor independence evaluation
export const V34_MIN_GRAM_EIGENVALUE = 0.20;

export function computeGramSpectrum3x3(vectors) {
  // Exact closed-form Viete trigonometric formula for 3x3 correlation Gram matrix
  // Returns {lambda_min, lambda_mid, lambda_max, det, kappa}

  // Validate input: exactly 3 vectors, each with dimension D >= 2, finite, nonzero norm
  if (!vectors || !Array.isArray(vectors) || vectors.length !== 3) {
    return { lambda_min: 0, lambda_mid: 0, lambda_max: 0, det: 0, kappa: Infinity };
  }

  const dim = vectors[0]?.length ?? 0;
  if (dim < 2) {
    return { lambda_min: 0, lambda_mid: 0, lambda_max: 0, det: 0, kappa: Infinity };
  }

  // Check all vectors have same dimension and are finite with nonzero norm
  for (let i = 0; i < 3; i++) {
    if (!vectors[i] || !Array.isArray(vectors[i]) || vectors[i].length !== dim) {
      return { lambda_min: 0, lambda_mid: 0, lambda_max: 0, det: 0, kappa: Infinity };
    }
    let normSq = 0;
    for (let j = 0; j < dim; j++) {
      if (!Number.isFinite(vectors[i][j])) {
        return { lambda_min: 0, lambda_mid: 0, lambda_max: 0, det: 0, kappa: Infinity };
      }
      normSq += vectors[i][j] * vectors[i][j];
    }
    if (normSq <= 0) {
      return { lambda_min: 0, lambda_mid: 0, lambda_max: 0, det: 0, kappa: Infinity };
    }
  }

  // Build 3x3 unit-diagonal cosine correlation Gram matrix G
  // G[a][b] = dot(v_a, v_b) / (norm(v_a) * norm(v_b))
  const norms = [];
  for (let i = 0; i < 3; i++) {
    let normSq = 0;
    for (let j = 0; j < dim; j++) {
      normSq += vectors[i][j] * vectors[i][j];
    }
    norms.push(Math.sqrt(normSq));
  }

  const G = Array.from({ length: 3 }, () => Array(3).fill(0));
  for (let a = 0; a < 3; a++) {
    for (let b = 0; b < 3; b++) {
      if (a === b) {
        G[a][b] = 1; // Unit diagonal
      } else {
        let dot = 0;
        for (let j = 0; j < dim; j++) {
          dot += vectors[a][j] * vectors[b][j];
        }
        G[a][b] = dot / (norms[a] * norms[b]);
      }
    }
  }

  // Extract correlation coefficients
  const r12 = G[0][1];
  const r13 = G[0][2];
  const r23 = G[1][2];

  // Compute s2_off = r12^2 + r13^2 + r23^2
  const s2_off = r12 * r12 + r13 * r13 + r23 * r23;

  // Handle degenerate case
  if (s2_off <= 1e-24) {
    return { lambda_min: 1, lambda_mid: 1, lambda_max: 1, det: 1, kappa: 1 };
  }

  // Viete trigonometric formula for eigenvalues
  const p = Math.sqrt(s2_off / 3);
  const c = Math.max(-1, Math.min(1, (r12 * r13 * r23) / (p * p * p)));
  const theta = Math.acos(c) / 3;

  // Compute three eigenvalues: 1 + 2*p*cos(theta), 1 + 2*p*cos(theta + 2*pi/3), 1 + 2*p*cos(theta + 4*pi/3)
  let lambda1 = 1 + 2 * p * Math.cos(theta);
  let lambda2 = 1 + 2 * p * Math.cos(theta + 2 * Math.PI / 3);
  let lambda3 = 1 + 2 * p * Math.cos(theta + 4 * Math.PI / 3);

  // Clamp at >= 0 to remove floating-point zero noise
  lambda1 = Math.max(0, lambda1);
  lambda2 = Math.max(0, lambda2);
  lambda3 = Math.max(0, lambda3);

  // Sort ascending
  const lambdas = [lambda1, lambda2, lambda3].sort((a, b) => a - b);
  const lambda_min = lambdas[0];
  const lambda_mid = lambdas[1];
  const lambda_max = lambdas[2];

  // Determinant: det = max(0, 1 + 2*r12*r13*r23 - s2_off)
  const det = Math.max(0, 1 + 2 * r12 * r13 * r23 - s2_off);

  // Condition number: kappa = lambda_max / lambda_min (if lambda_min > 1e-15)
  const kappa = lambda_min > 1e-15 ? lambda_max / lambda_min : Infinity;

  return { lambda_min, lambda_mid, lambda_max, det, kappa };
}

export function evaluateGramSponsorIndependenceV34({
  vectors,
  evaluatorFloorBp,
  minEvaluatorFloorBp = 6000,
  minEigenvalue = V34_MIN_GRAM_EIGENVALUE,
}) {
  const spectrum = computeGramSpectrum3x3(vectors);

  // Check if minimum eigenvalue meets threshold
  const eigenvalueOk = spectrum.lambda_min >= minEigenvalue;

  // Check if evaluator floor basis points meets threshold
  const floorBpOk = evaluatorFloorBp >= minEvaluatorFloorBp;

  // Vetoed if either condition fails
  const vetoed = !eigenvalueOk || !floorBpOk;

  return {
    ok: !vetoed,
    vetoed,
    spectrum,
    eigenvalue_ok: eigenvalueOk,
    floor_bp_ok: floorBpOk,
    reason: vetoed
      ? (!eigenvalueOk ? "lambda_min below threshold" : "evaluator_floor_bps below threshold")
      : "passed",
  };
}
