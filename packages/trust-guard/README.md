# @tandabill/trust-guard

Pre-payment verification middleware for **EIP-712 TrustAttestationV2 (v4) capacity leases**.

Shipped under WAVE_SOVEREIGN_11 / Card `t_9d121347` (Card A, shard of `t_9d121345`).

## What it does

Verifies a presented attestation + signature before any payment path runs:

1. **Shape** — required fields, address/bytes32/uint formats, `capacity > 0`, `leaseStart < leaseExpiry`, valid status enum.
2. **Chain binding** — attestation `chainId` must equal the configured chain (e.g. `480`, World Chain mainnet).
3. **EIP-712 signature** — domain `{ name: "TrustAttestationV2", version: "4", chainId, verifyingContract }`; recovered signer must be in the issuer allowlist **and** equal `attestation.issuer`.
4. **Lease window** — active window required for ALLOW.
5. **Issuer-declared status** — `ACTIVE (0)` / `DEGRADED (1)` / `QUARANTINED (2)`.

## Decisions — explicit band separation

| Band | Meaning | `recoverable` | HTTP (middleware) |
|---|---|---|---|
| `ALLOW` | valid v4 lease, active window, trusted issuer | `false` | delegates to `next()` |
| `DEGRADED` | lease not yet active, lease expired, or issuer status degraded — payment held, retry after renewal/re-attestation | `true` | `409` |
| `QUARANTINED` | malformed payload, invalid signature, untrusted/mismatched issuer, chain mismatch, issuer-signed quarantine — hard block | `false` | `403` |

The two failure bands are **disjoint code sets** (enforced by `test/trust-guard.test.js`): a DEGRADED outcome never carries a QUARANTINED code and never auto-escalates; a QUARANTINED outcome is terminal and is released only by an out-of-band procedure, never by the middleware itself.

## Deliberately out of scope

- **Zero Part-1 enclave weights or private spline parameters.** This package verifies signed attestations only; all trust-scoring internals live outside it and are absent by construction (the test suite asserts no `enclave`/`spline` tokens exist anywhere in `src/`).
- No on-chain nonce burn / replay registry — uniqueness is the attestation registry's job.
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

## Test

```sh
npm install
npm test   # node --test, ethers v6
```
