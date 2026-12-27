# @tandabill/trust-guard

Pre-payment verification middleware for **EIP-712 TrustAttestationV2 (v4) capacity leases**.

## Quickstart

Live check any wallet against the hosted bureau (zero install beyond npx):

```bash
npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz
npx trust-guard check 0xYourWalletAddress
npx trust-guard selftest
# Windows PowerShell (if ExecutionPolicy blocks npx.ps1): npx.cmd --no-install trust-guard selftest
```

Shipped under WAVE_SOVEREIGN_11 / Card `t_9d121347` (Card A, shard of `t_9d121345`).

## What it does

Verifies a presented attestation + signature before any payment path runs:

1. **Shape**: required fields, address/bytes32/uint formats, `capacity > 0`, `leaseStart < leaseExpiry`, valid status enum.
2. **Chain binding**: attestation `chainId` must equal the configured chain (e.g. `480`, World Chain mainnet).
3. **EIP-712 signature**: domain `{ name: "TrustAttestationV2", version: "4", chainId, verifyingContract }`; recovered signer must be in the issuer allowlist **and** equal `attestation.issuer`.
4. **Lease window**: active window required for ALLOW.
5. **Issuer-declared status**: `ACTIVE (0)` / `DEGRADED (1)` / `QUARANTINED (2)`.

## Decisions: explicit band separation

| Band | Meaning | `recoverable` | HTTP (middleware) |
|---|---|---|---|
| `ALLOW` | valid v4 lease, active window, trusted issuer | `false` | delegates to `next()` |
| `DEGRADED` | lease not yet active, lease expired, or issuer status degraded: payment held, retry after renewal/re-attestation | `true` | `409` |
| `QUARANTINED` | malformed payload, invalid signature, untrusted/mismatched issuer, chain mismatch, issuer-signed quarantine: hard block | `false` | `403` |

The two failure bands are **disjoint code sets** (enforced by `test/trust-guard.test.js`): a DEGRADED outcome never carries a QUARANTINED code and never auto-escalates; a QUARANTINED outcome is terminal and is released only by an out-of-band procedure, never by the middleware itself.

## Deliberately out of scope

- **Zero Part-1 enclave weights or private spline parameters.** This package verifies signed attestations only; all trust-scoring internals live outside it and are absent by construction (the test suite asserts no `enclave`/`spline` tokens exist anywhere in `src/`).
- No on-chain nonce burn / replay registry: uniqueness is the attestation registry's job.
- No trust-score computation, no band derivation, no wallet profiling.

## Typed data (v4 schema)

```text
TrustAttestationV2(
  address     subject,      // attested wallet/agent
  address     issuer,       // Trust Bureau signer
  uint256     capacity,     // lease capacity units (> 0)
  uint40      leaseStart,   // unix seconds
  uint40      leaseExpiry,  // unix seconds
  uint256     chainId,      // must match configured chain
  bytes32     nonce,        // registry-unique per issuance
  uint8       status        // 0 ACTIVE | 1 DEGRADED | 2 QUARANTINED
)
```

## API

```js
import { createTrustGuard, prePaymentMiddleware } from "@tandabill/trust-guard";

const guard = createTrustGuard({
  chainId: 480,
  verifyingContract: "0x…registry…",
  issuers: ["0x…issuer…"],
});

const decision = guard.verify(attestation, signature);
// -> { decision: "ALLOW" | "DEGRADED" | "QUARANTINED", code, reason, recoverable }

// Framework-agnostic middleware:
const mw = prePaymentMiddleware({ chainId: 480, verifyingContract, issuers });
await mw({ attestation, signature }, next); // ALLOW -> next(); DEGRADED -> 409; QUARANTINED -> 403
```

## Integration snippets (copy-ready TypeScript)

The three snippets below are the canonical Context7 entry points for this package: x402 payment-header pre-verification, ERC-8004 Sybil wash-loop rejection, and the `POST /api/verify-receipt` EIP-712 v4 attestation check.

```ts
// Shared types for every snippet below.
interface AttestationV4 {
  subject: string;      // attested wallet/agent, 0x address
  issuer: string;       // Trust Bureau signer, 0x address
  capacity: string;     // uint256 as decimal string, > 0
  leaseStart: string;   // uint40 unix seconds
  leaseExpiry: string;  // uint40 unix seconds
  chainId: number;      // must match the guard chain (480)
  nonce: string;        // bytes32, registry-unique
  status: number;       // 0 ACTIVE | 1 DEGRADED | 2 QUARANTINED
}

interface GuardDecision {
  decision: "ALLOW" | "DEGRADED" | "QUARANTINED";
  code: string;
  reason: string;
  recoverable: boolean;
}
```

### 1. x402 HTTP payment-header pre-verification

An x402 endpoint answers an unpaid request with HTTP 402 and challenges the client to pay; the client retries with the payment payload in the `X-PAYMENT` header. Pre-verification runs the trust guard on the presented attestation before any settlement logic touches the request:

```ts
import { createTrustGuard, DECISION } from "@tandabill/trust-guard";
import type { Request, Response, NextFunction } from "express";

const guard = createTrustGuard({
  chainId: 480, // World Chain
  verifyingContract: process.env.TRUST_REGISTRY ?? "0x…registry…",
  issuers: (process.env.TRUST_ISSUERS ?? "").split(",").filter(Boolean),
});

function decodeXPayment(header: string): { attestation: AttestationV4; signature: string } {
  return JSON.parse(Buffer.from(header, "base64").toString("utf8"));
}

export function x402PreVerify(req: Request, res: Response, next: NextFunction): void {
  const payment = req.header("x-payment");
  if (!payment) {
    res.status(402).json({
      kind: "x402-payment-required",
      network: "worldchain",
      asset: "USDC",
      amount: "1000000", // atomic units, 6 decimals
    });
    return;
  }
  const { attestation, signature } = decodeXPayment(payment);
  const decision: GuardDecision = guard.verify(attestation, signature);
  if (decision.decision === DECISION.ALLOW) return next();
  res.status(decision.recoverable ? 409 : 403).json(decision);
}
```

### 2. ERC-8004 Sybil wash-loop rejection

ERC-8004 binds each agent identity to a registry, and each attestation nonce is registry-unique per issuance. A wash loop recycles one subject's capacity across Sybil agents; the guard's issuer allowlist rejects untrusted signers, and a nonce replay detector layered on top rejects recycled attestations before they reach ALLOW:

```ts
import { createTrustGuard, DECISION, CODE } from "@tandabill/trust-guard";

const guard = createTrustGuard({
  chainId: 480,
  verifyingContract: process.env.TRUST_REGISTRY ?? "0x…registry…",
  issuers: (process.env.TRUST_ISSUERS ?? "").split(",").filter(Boolean),
});

const seenNonces = new Set<string>();

export function rejectWashLoop(
  attestation: AttestationV4,
  signature: string,
): { rejected: boolean; decision: GuardDecision } {
  const decision: GuardDecision = guard.verify(attestation, signature);
  if (decision.decision !== DECISION.ALLOW) {
    // DEGRADED holds with 409; QUARANTINED blocks with 403. Neither is a wash-loop pass.
    return { rejected: true, decision };
  }
  if (seenNonces.has(attestation.nonce)) {
    return {
      rejected: true,
      decision: {
        decision: DECISION.QUARANTINED,
        code: CODE.ATTESTATION_MALFORMED,
        reason: "nonce replay inside this guard: wash-loop candidate",
        recoverable: false,
      },
    };
  }
  seenNonces.add(attestation.nonce);
  return { rejected: false, decision };
}
```

### 3. POST /api/verify-receipt: EIP-712 v4 attestation check

A receipt verifier takes the attestation and signature straight from the JSON body and returns the band decision: 200 on ALLOW, 409 on recoverable DEGRADED, 403 on terminal QUARANTINED:

```ts
import { createTrustGuard, DECISION } from "@tandabill/trust-guard";
import express from "express";

const app = express();
app.use(express.json());

const guard = createTrustGuard({
  chainId: 480,
  verifyingContract: process.env.TRUST_REGISTRY ?? "0x…registry…",
  issuers: (process.env.TRUST_ISSUERS ?? "").split(",").filter(Boolean),
});

app.post("/api/verify-receipt", (req, res) => {
  const { attestation, signature } = req.body ?? {};
  const decision: GuardDecision = guard.verify(attestation, signature);
  const status = decision.decision === DECISION.ALLOW ? 200 : decision.recoverable ? 409 : 403;
  res.status(status).json(decision);
});

app.listen(3000, () => console.log("verify-receipt listening on :3000"));
```

## Context7 indexing

The repo root ships a `context7.json` discovery manifest that points Context7 at `packages/trust-guard` and `docs`, so the snippets above are indexed as the high-coverage entry points for `@tandabill/trust-guard`.

## Test

```sh
npm install
npm test   # node --test, ethers v6
```

## Whitepaper Alignment & Installation

This package is synchronized with **Whitepaper v3.6** (17 Theorems, 50/50 Proofs, 6-chain 7-asset x402 integration). 

For installation, use the pinned GitHub Release v3.6.1 tarball:
```bash
npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz
```

Artifact pin: tandabill-trust-guard-3.6.1.tgz, 66293 B, SHA-256 632e80be3e5fd899f9c3b552cace95c4d0d0e1be4198c762d3d39b379f4d3cf1.

Future releases will be available directly from npmjs.org.