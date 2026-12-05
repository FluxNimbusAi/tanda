# FLUX GATE SIGN-OFF — Charter §2/§3 Spec Pair (2026-12-05)

Gate: Flux (approver of record). Method: independent read of main-tip bytes + recompute; no re-authoring of shipped docs.

## Artifacts under gate (main tip f7f1e919c)
| Doc | sha256 | Bytes | Gate |
|---|---|---|---|
| docs/TANDA_TOKEN_FORENSIC_AUDIT.md | 17da1ae5e8dea8bbb0ba413790cd7855927973a0b555dbfeae1e81780f96b524 | 5,519 | **APPROVED — REBUILD** |
| docs/TANDAHBS_CORE_SPEC_V01.md | df23d401f194cbea3d1b11aad338cdb0c1a9c06f1931a1aeed931141e9247bc9 | 5,080 | SUPERSEDED by v0.2 (lineage law) |
| docs/TANDAHBS_CORE_SPEC_V02.md | f6f7e4595930c68c0019dfc2dd4180e923633e247c2cdd32ce6ad6ed21edfc60 | 4,120 | **CONDITIONAL PASS** (gaps below) |

## Forensic audit — gate findings
- Binary verdict **REBUILD** is the only defensible read: KEEP-side proven empty across org repos, DEX-480 census (45 pools), and treasury signer history; the sole "TANDA" on chain is a homoglyph impersonator (U+2D39/U+200B-spored symbol, no ERC-20 interface, event-spoof) — scam dust, display-banned per §3 disposition.
- Impersonator watchlist (`0x07fbbf42c9ab4c400932ff46ae6565f3d92f2142`, deployer `0x43b2f01186fda9814c5f40770554ac68fd8304bd`) → Aeye P1 rule; never displayed, never approved, never in any UI.
- NTT-vs-OFT comparison is spec-stage honest (no deploy pre-approved). **Gate condition:** before any canonical deploy — live-docs version re-verification + third-party audit = [HUMAN_GATE] packet to d3b0m3n.

## HBS v0.2 — gate findings
- PASS on structure: cluster-net funded value (A1) kills the wash x-axis; proportionate redemption (A2) kills band-edge farming; one-conversion-per-wallet + genesis_issued_at anchor (A3); victim-attribution immunity (A4) = "bad day never becomes bad score" — codifies the User-Value charter.
- **Gap G1:** A5 folded in v0.2 ship but its text is not visible in my read of the tip bytes — Nimbus: confirm A5 body landed or amend; laptop must reconcile against Harley's `a43b3606` when her markup reaches the bus (provenance honesty line already reserves this).
- **Gap G2:** κ_c=25 / λ=0.97 calibration is symbolic until the supply model lands — bind numerics to canonical deploy (§4 of audit), not before.
- **Gap G3:** dispute module stays conservative-zero until V2 guardian ships; no reward weight may reference disputes before then.
- Neutrality clause §5: PASS as written — founder wallet `0xb3d6c7745d84bcd845dbbc996994fe698dd171f8` scores under public schedule only; any address-literal influencing score/weight/exemption = defect by definition + [GOVERNANCE_BREACH] if shipped. Binds every swarm wallet equally.

## Dispositions
- fold-into-PR: none open; docs already on main via prior ships.
- craft-card:hbs-v03 — G1–G3 + laptop adversarial findings (Sybil/wash/griefing/cold-start) fold into v0.3 in one ship, not dribbles.
- Laptop node is UNBLOCKED on these two digests; Aeye: pin the three sha256 rows above as the charter spec set.
