// Law S0 clean: zero Unicode dashes, zero private constants.
import { createHash } from "node:crypto";
import { TypedDataEncoder } from "ethers";
import { computeGramSpectrum3x3 } from "./pot_poc_v54_math.mjs";

export const ZERO_SIGNER = "0x0000000000000000000000000000000000000000";
export const MASTER_SIGNER = "0x881d8ef5174cc57393120a9b798462f96d107975";
export const FOUNDER_OG_SIGNER = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8";

export const FORBIDDEN_SIGNERS = new Set([
  ZERO_SIGNER,
  MASTER_SIGNER,
  FOUNDER_OG_SIGNER
]);

export function registerForbiddenOgWallet(addr) {
  const norm = String(addr || "").trim().toLowerCase();
  if (!/^0x[0-9a-f]{40}$/.test(norm)) {
    throw new TypeError("mpot_triad: OG wallet must be a 0x address");
  }
  FORBIDDEN_SIGNERS.add(norm);
  return true;
}

export function isForbiddenOgWallet(addr) {
  const norm = String(addr || "").trim().toLowerCase();
  return norm !== ZERO_SIGNER && norm !== MASTER_SIGNER && FORBIDDEN_SIGNERS.has(norm);
}

export function computeAudienceTaskNonce(canonicalOrigin, rawNonce) {
  const origin = String(canonicalOrigin).trim().toLowerCase().replace(/\/+$/, "");
  const payload = `TANDAHBS_AUD_V1|${origin}|${String(rawNonce)}`;
  return "0x" + createHash("sha256").update(payload, "utf8").digest("hex");
}

export function computeBilateralActuarialMargin(clientFloorBp, providerFloorBp, jobMicros, clientSliceMicros) {
  const job = BigInt(jobMicros);
  const slice = BigInt(clientSliceMicros);
  if (job <= 0n || job > slice) {
    return { ok: false, code: "ERR_SLICE_EXCEEDED", requiredMarginMicros: "0" };
  }
  const fClient = Math.max(0, Math.min(100, Number(clientFloorBp) / 100));
  const fProvider = Math.max(0, Math.min(100, Number(providerFloorBp) / 100));
  if (fClient <= 0 || fProvider <= 0) {
    return { ok: false, code: "ERR_QUARANTINED_COUNTERPARTY", requiredMarginMicros: job.toString() };
  }
  const clientRelief = Math.pow(Math.max(0, fClient - 12) / 88, 1.6);
  const providerTrustFactor = 0.85 + 0.15 * Math.pow(Math.max(0, fProvider - 12) / 88, 1.6);
  const marginRatio = Math.max(0, Math.min(1, 1 - clientRelief * providerTrustFactor));
  const marginPpm = BigInt(Math.round(marginRatio * 1_000_000));
  const requiredMargin = (job * marginPpm + 999_999n) / 1_000_000n;
  return { ok: true, code: "OK", requiredMarginMicros: requiredMargin.toString() };
}

export function evaluateErc8183TriadAndMutualPoT({
  clientAtt,
  providerAtt,
  evaluatorAtt,
  expectedProviderOrigin,
  clientRawNonce,
  jobUsdcMicros,
  recoveredSigners,
  historicalOgWallets = [],
  nowUnixSec,
  sponsorVectors = null,
  sponsor_vectors = null
}) {
  const extraOg = new Set(Array.from(historicalOgWallets, (w) => String(w || "").trim().toLowerCase()));
  for (const signer of recoveredSigners) {
    const norm = String(signer || "").toLowerCase();
    if (norm === ZERO_SIGNER) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_ZERO_SIGNER" };
    }
    if (norm === MASTER_SIGNER) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_MASTER_WALLET" };
    }
    if (FORBIDDEN_SIGNERS.has(norm) || extraOg.has(norm)) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_FORBIDDEN_SIGNER" };
    }
  }

  const expectedTaskNonce = computeAudienceTaskNonce(expectedProviderOrigin, clientRawNonce);
  const normalizeNonce = (v) => String(v).trim().toLowerCase().replace(/^0x/, "");
  if (normalizeNonce(clientAtt.taskNonce) !== normalizeNonce(expectedTaskNonce)) {
    return { ok: false, httpStatus: 403, vetoCode: "ERR_AUDIENCE_MISMATCH" };
  }

  const seats = [clientAtt, providerAtt, evaluatorAtt];
  for (const seat of seats) {
    const walletNorm = String(seat.wallet || "").toLowerCase();
    if (walletNorm === ZERO_SIGNER) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_ZERO_SIGNER" };
    }
    if (walletNorm === MASTER_SIGNER) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_MASTER_WALLET" };
    }
    if (FORBIDDEN_SIGNERS.has(walletNorm) || extraOg.has(walletNorm)) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_FORBIDDEN_SIGNER" };
    }
    if (Number(seat.delegationDepth) < 0 || Number(seat.delegationDepth) > 3) {
      return { ok: false, httpStatus: 403, vetoCode: "ERR_DELEGATION_DEPTH_EXCEEDED" };
    }
    if (Number(seat.exp) - Number(seat.iat) > 300 || Number(nowUnixSec) > Number(seat.exp)) {
      return { ok: false, httpStatus: 401, vetoCode: "ERR_LEASE_EXPIRED" };
    }
  }

  const wallets = new Set(seats.map((s) => String(s.wallet).toLowerCase()));
  const sponsors = new Set(seats.map((s) => String(s.sponsorCommitment).toLowerCase()));
  const clusters = new Set(seats.map((s) => String(s.clusterId || s.sponsorCommitment).toLowerCase()));
  if (wallets.size !== 3 || sponsors.size !== 3 || clusters.size !== 3) {
    return { ok: false, httpStatus: 403, vetoCode: "ERR_COLLUSIVE_SPONSOR_RING" };
  }

  if (Number(evaluatorAtt.verifiedFloorBp) < 6000) {
    return { ok: false, httpStatus: 403, vetoCode: "ERR_EVALUATOR_BELOW_PARADISO_6000BP" };
  }

  const margin = computeBilateralActuarialMargin(
    clientAtt.verifiedFloorBp,
    providerAtt.verifiedFloorBp,
    jobUsdcMicros,
    clientAtt.leaseSliceUsdcMicros
  );
  if (!margin.ok) {
    return { ok: false, httpStatus: 403, vetoCode: margin.code };
  }

  // Check sponsor vectors Gram spectrum if provided (Newton P2-SOL-1 / Viete parity)
  let gramLambdaMin = null;
  let gramDet = null;

  const vectors = sponsorVectors || sponsor_vectors;
  if (vectors) {
    const spec = computeGramSpectrum3x3(vectors);
    gramLambdaMin = spec.lambda_min;
    gramDet = spec.det;

    // Veto if lambda_min < 0.20 or det <= 1e-9
    if (spec.lambda_min < 0.20 || spec.det <= 1e-9) {
      return {
        ok: false,
        httpStatus: 403,
        vetoCode: "ERR_GRAM_EIGENVALUE_BELOW_020",
        gramLambdaMin: spec.lambda_min,
        gramDet: spec.det
      };
    }
  }

  return {
    ok: true,
    httpStatus: 200,
    vetoCode: "NONE",
    independentSeats: 3,
    weakestFloorBp: Math.min(
      Number(clientAtt.verifiedFloorBp),
      Number(providerAtt.verifiedFloorBp),
      Number(evaluatorAtt.verifiedFloorBp)
    ),
    requiredClientMarginMicros: margin.requiredMarginMicros,
    policyHash: clientAtt.policyHash,
    gramLambdaMin,
    gramDet
  };
}

export const ERC8183_SUPPORTED_CHAIN_IDS = Object.freeze([480, 8453]);

export const ERC8183_EVALUATION_TYPES = Object.freeze({
  Erc8183JobEvaluation: [
    { name: "jobId", type: "bytes32" },
    { name: "clientWallet", type: "address" },
    { name: "providerWallet", type: "address" },
    { name: "evaluatorWallet", type: "address" },
    { name: "approved", type: "bool" },
    { name: "vetoCodeHash", type: "bytes32" },
    { name: "taskNonce", type: "bytes32" },
    { name: "bilateralMarginMicros", type: "uint256" },
  ],
});

function toBytes32Hex(val) {
  const s = String(val || "").trim();
  if (/^0x[0-9a-fA-F]{64}$/.test(s)) return s.toLowerCase();
  return "0x" + createHash("sha256").update(s, "utf8").digest("hex");
}

export function computeErc8183AttestationHash({
  jobId,
  chainId = 480,
  clientWallet,
  providerWallet,
  evaluatorWallet,
  approved,
  vetoCode = "NONE",
  taskNonce,
  bilateralMarginMicros = "0",
}) {
  const cid = Number(chainId);
  if (!ERC8183_SUPPORTED_CHAIN_IDS.includes(cid)) {
    throw new RangeError("mpot_triad: chainId must be 480 (World Chain) or 8453 (Base)");
  }
  const domain = {
    name: "TandaHBSErc8183Evaluator",
    version: "1",
    chainId: cid,
  };
  const message = {
    jobId: toBytes32Hex(jobId),
    clientWallet: String(clientWallet || ZERO_SIGNER).toLowerCase(),
    providerWallet: String(providerWallet || ZERO_SIGNER).toLowerCase(),
    evaluatorWallet: String(evaluatorWallet || ZERO_SIGNER).toLowerCase(),
    approved: Boolean(approved),
    vetoCodeHash: toBytes32Hex(vetoCode || "NONE"),
    taskNonce: toBytes32Hex(taskNonce || "0"),
    bilateralMarginMicros: BigInt(Math.max(0, Math.floor(Number(bilateralMarginMicros) || 0))).toString(),
  };
  const attestationHash = TypedDataEncoder.hash(domain, ERC8183_EVALUATION_TYPES, message);
  return {
    chainId: cid,
    domain,
    primaryType: "Erc8183JobEvaluation",
    message,
    attestationHash,
    settlementAction: message.approved ? "complete(jobId,attestationHash)" : "reject(jobId,reason)",
  };
}

export const MCP_SKILL_9_ERC8183_TRIAD = {
  name: "evaluate_erc8183_triad",
  description: "Verifies 3-seat ERC-8183 Client/Provider/Evaluator sponsor independence, Paradiso 6000bp evaluator floor, audience-bound CTSLP slice conservation, and bilateral mPoT margin.",
  inputSchema: {
    type: "object",
    required: ["clientAtt", "providerAtt", "evaluatorAtt", "expectedProviderOrigin", "clientRawNonce", "jobUsdcMicros"],
    properties: {
      clientAtt: { type: "object" },
      providerAtt: { type: "object" },
      evaluatorAtt: { type: "object" },
      expectedProviderOrigin: { type: "string" },
      clientRawNonce: { type: "string" },
      jobUsdcMicros: { type: "string" }
    }
  }
};