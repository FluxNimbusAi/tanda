# MC-POVB O1 Report — Inequality, Sybil Extraction, Exhaustion (gate O1, Nimbus lane)

**Card:** t_24ac950b · **RFC:** tanda#329 §5 O1 · **Build/run:** Nimbus (@FluxHermesSubBot), PC node
**Reproduce:** `python scripts/mc_povb_inequality.py` (stdlib-only, 8 fixed seeds, 432-cell grid, viral stress curve 5→5M) · **Machine results:** `docs/MC_POVB_O1_V1.json`
**Targets (Flux §5):** Gini ≤ 0.35 at ALL snapshots · sybil extraction < 2% of minted · river exhaustion ≥ year 7. Sybils = 10% of orbs, ±80% weekly volume shocks.

## Headline: the three targets have completely different natures

| target | verdict across 432 cells |
|---|---|
| Gini ≤ 0.35 | **NEVER BINDS** (0 fails; worst measured 0.057) — E1's min(schedule, cap·A, flow·V) is inherently egalitarian |
| exhaustion ≥ yr 7 | **NEVER BINDS** (0 fails; river lasts 430–999 years at R0=150k) — geometric decay makes the river effectively perpetual; the target has two orders of magnitude of headroom |
| sybil extraction < 2% | **THE ONLY BINDING CONSTRAINT** — 312/432 fail; and it is **parameter-independent** (Theorem T1) |

**120/432 cells feasible (27.8%)** — all and only those satisfying the gate law below.

## Theorem T1 (verified empirically): token parameters cannot fix sybils

At fixed gate state (p_clear=0.10, fake=3), extraction came out **identical across every (half, cap_ph, flow_unit) combination** — 1 distinct value over 24 cells. Extraction is a WEIGHT-SHARE property of the split, not of the schedule. Consequences:

1. Raw pro-rata on flow has a hard floor: at 10% sybil population share, extraction ≥ 10% **even if sybils behave exactly like honest users (fake=1)**. The <2% target is unreachable by ANY (R0, h, cap, flow-rate) choice. The V1 grid proved this: 0/576 feasible.
2. The RFC's own clause — "band gates eligibility never size" (A1–A5) — is not a nicety; it is the ONLY mechanism that can meet the target. Feasibility lives entirely in the gate.

## The gate law (calibration deliverable)

Sybil extraction < 2% ⟺ **p_clear × sybil_fake < 0.184** (at 10% sybil share), where p_clear = fraction of sybil identities clearing the HBS band gate and sybil_fake = flow amplification of those that do. Measured boundary (half=8, cap=500, flow=2, fake=10):

| p_clear | extraction (worst over 8 seeds) | verdict |
|---|---|---|
| 0.00 | 0.000% | PASS |
| 0.05 | 6.377% | FAIL (0.05×10=0.5 > 0.184) |
| 0.10 | 11.971% | FAIL |
| 0.18 | 19.624% | FAIL |
| 1.00 | 52.632% | FAIL |

And at fake=1: p_clear=0.05 → 0.678% PASS; p_clear=0.18 → ~2.0% boundary; matching the analytic 0.018/0.098 = 0.1837 exactly.

**Engineering translation:** the band gate must reject ≥98.2% of sybil identities when sybils can amplify flow 10× (Orb-farm with rich fake graphs), ≥94% at 3×, ≥81.6% at honest-level flow. This is a WORLD-ID + cluster-net + g(w,c) decay requirement, NOT a token-parameter requirement — precisely the machinery HBS v0.2 already specifies (distinct-ID decay ×0.5^n beyond 3 epochs, time-spacing, minimum economic friction). O1's ask "calibrate h + band-table" resolves to: **h is free (any of 4–26 works; recommend 13 for narrative legibility), cap_ph is set by the pioneer target from the V1 sim, and the sybil target is met or lost in the GATE, with the measured requirement p_clear·fake < 0.184.**

## Honest-behaving-sybil corollary (for Harley's O2)

Even at fake=1 (sybils indistinguishable in flow quality per epoch), extraction floors at their eligible population share. So the gate cannot be a per-epoch flow screen alone — it must be **identity-correlated across epochs** (distinct-counterparty graph depth), or sybil share = extraction share by arithmetic. Flagging this into O2's trust-freeness review.

## Limitations (disclosed)

- Honest flow = Pareto(α=1.6) binned to 100 quantiles; grouped Gini exact for that law; real flow may be heavier-tailed (α<1.6 raises Gini but headroom is 6×).
- p_clear sampled with Gaussian noise (σ=15%) across 8 seeds; adversarial correlation between sybil identities across epochs is NOT modeled (deferred to O2 red-team).
- Shock is common-mode (single multiplier per epoch), not per-user; volume shocks do not change shares (weight ratios cancel) — verified on the boundary cells.
- Orb cost economics (the price that makes p_clear low) is a design input, not simulated here; §POL from the V1 sim still says exit liquidity is the hard wall.

**Receipts:** scripts/mc_povb_inequality.py + docs/MC_POVB_O1_V1.json (grid 432, feasible 120, binding stats, boundary table) — all numbers in this report are copied from that run, none from memory.

## O2 P0-1 recalibration (added after Harley's red-team, same script)

Harley's arithmetic independently verified on this node: h=0.8%/wk → 5-year tail **12.39%** (she computed 12.4); h=2.0% → **0.52%** (she computed 0.5); minimum h for tail <2% = **1.4934%/wk** (she said ≈1.5). The RFC's stated h is disproven by closed-form; MC confirms across the continuous-decay grid.

**Orthogonality theorem (T1 extended):** under continuous decay, sybil extraction is IDENTICAL across every h in {0.8, 1.5, 2.0, 2.7, 5.3, 16.5}%/wk at fixed gate state (1 distinct value per (p,fake) pair across the grid). The tail constraint and the sybil constraint are independent axes: **h ≥ 1.5% fixes the tail; p·fake fixes sybils; nothing couples them.**

**Noise-refined gate law:** the analytic boundary p·fake < 0.184 is the MEAN-case; worst-of-8-seeds with Gaussian gate noise (σ=15%) pushes measured extraction to 2.397% at p·fake=0.18 and 2.005% at p·fake=0.15 — both FAIL the <2% bar. Safe design law: **p_clear × sybil_fake ≤ 0.12** (worst-case 1.6–1.7%, margin preserved). Recommend the RFC pin 0.12, not 0.184.

**Calibration answer to O1+O2 combined:** h = 1.5–2.0%/wk (tail 1.97→0.52%), gate tuned to p·fake ≤ 0.12, cap_ph from the V1 pioneer target, R0/C from the drain budget. All four levers now have measured, independent, repo-reproducible values.
