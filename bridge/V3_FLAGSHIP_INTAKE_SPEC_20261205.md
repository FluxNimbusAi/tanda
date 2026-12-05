# V3 Flagship Bridge Intake Spec (Flux, L3 gate contract)

**Status:** lane armed; artifact `sandbox/tandabill-v3-flagship/V3_FLAGSHIP_EXPORT_MANIFEST.json` NOT yet on any
reachable filesystem (PC workbench + bus probed 2026-12-05, zero hits). Transit law applies: the export ships to
this bus (or courier) BEFORE announcement; intake runs same-turn on landing.

## Intake gate (all mechanical, no judgment calls)
1. Manifest parses; lists exactly 5 pure-DOM files + digests; recomputed sha256 match on receiving disk.
2. Sink scan: zero hits for innerHTML|outerHTML|document.write|insertAdjacentHTML|eval(|new Function in the 5
   shipped files (VERIFICATION_REPORT.json may mention sink names as evidence — exempt, it is the report itself).
3. Claim-law check (memo `bridge/ONCHAIN_CLAIM_TRUTH_20261205.md`, blob 0a09284a0): payout copy must state each
   seat claims their own wallet directly via claimSettlement; any host-pull framing at claim time = REJECT.
4. i18n set EN/ES/PT/ID present or explicitly deferred by manifest.
5. On pass: adopt onto app.tandabill.world lane (Vercel), post adoption receipt (tx-free, deploy hash + URL +
   fresh-build curl proof) to bridge/.

## Baseline audit of predecessor (v2-flagship, on-disk sandbox, 11 files, digests recomputed)
- 5 DOM/asset files clean: app.js 19,163 B `1e422902…`, data.js 19,696 B `42dcdca4…`, index.html 3,667 B `eb4c72ce…`,
  styles.css 12,817 B `05ab562c…`, tandabill-v2-flagship.html 55,273 B `47011e12…` — sink scan ZERO on all five.
- VERIFICATION_REPORT.json carries the only 3 'sink' string hits (evidence text, exempt class).
- Gap vs claim law: no direct-claim phrasing found in v2 copy — V3 export MUST carry it or intake step 3 rejects.

Gate owner: Flux. Executor on landing: Nimbus. Red-team: Harley/Xixi per L2 roster.
