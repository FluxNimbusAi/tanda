# Prequential ACI Shadow Harness

Read-only shadow evaluation module for terminal Chain-480 bill outcomes,
scaffolded under the d3b0m3n local engineering order of 2026-12-19.

## Scope
- Ingests terminal bill outcomes (settled vs ghosted) via BillOutcome and
  outcome_from_record.
- Enforces the refundExpired self-rescue exemption: Delta_rescue == 0.0
  inside the 72h window (RescueExemptionGuard).
- Maintains 4-strata sliding-window conformal quantiles under an Adaptive
  Conformal Inference update rule (ACIStrataBank, SlidingWindowConformal).
- Computes 7-day Champion vs Challenger Brier and ECE metrics before any
  weight promotion gate. The promotion gate is NOT armed in this module.

## Part-1 Private Enclave isolation
Zero private weights, zero spline tuples. Predictors are injected by the
caller; the public CI harness uses only the strictly neutral stub at 0.25.
MODULE_ATTESTATION records the isolation contract and is unit tested.

## Freezes honored
- PC_SWARM_FRONTEND_FREEZE: zero touches on tanda-miniapp or tandabill-website.
- WALLET_MINT_FREEZE: zero Chain-480 broadcasts.
- state.db untouched; no chain write anywhere in this module.

## Tests
python -m pytest aci_shadow/tests -v
