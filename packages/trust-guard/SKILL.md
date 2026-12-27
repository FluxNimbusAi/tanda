---
name: trust-guard
description: EIP-712 attestation verification band gate for the TandaBill trust lane (card t_9d121401).
---

# @tandabill/trust-guard

Pre-payment verification middleware for **EIP-712 TrustAttestationV2 (v4) capacity leases**.  Shipped under WAVE_SOVEREIGN_11 / Card `t_9d121347` (Card A, shard of `t_9d121345`). 

## Scope contract

packages/trust-guard/src is strictly JS EIP-712 verification: zero scoring
internals, zero enclave tokens, no replay state. The canonical Python
reference equations (trust_guard_reference.py plus tests/
test_pot_v4_invariants.py) are a ground-truth oracle lane only and are
never wired into src.

## Cold Install (GitHub Release v3.6.1 Tarball)

```bash
npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz
npx trust-guard selftest
```

Artifact pin: tandabill-trust-guard-3.6.1.tgz, 66293 B, SHA-256 632e80be3e5fd899f9c3b552cace95c4d0d0e1be4198c762d3d39b379f4d3cf1.

## Bands

ALLOW (recoverable false), DEGRADED (recoverable true), QUARANTINED
(terminal; band disjoint from DEGRADED).

## Lanes

node test runner: packages/trust-guard, `node --test test/`
pytest reconciliation lane: repo root, `python -m pytest tests/test_pot_v4_invariants.py`

## Fixtures

test/harley_leg1_attestation_vectors.json (ephemeral leg-1 ERR boundary
vectors), test/err_vectors_fixture.test.js (zero-dependency integrity
gate), test/ephemeral_err_vectors.test.js (ethers-backed boundary
checks). Law S0 byte hygiene (LF, no BOM, trailing LF, no U+2014 or
U+2013) per tests/test_hbs_v35_reconciliation.py:180.
