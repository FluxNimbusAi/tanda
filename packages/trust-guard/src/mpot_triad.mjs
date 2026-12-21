// Law S0 clean: zero Unicode dashes, zero private constants.
import { createHash } from "node:crypto";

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
  nowUnixSec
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
    policyHash: clientAtt.policyHash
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