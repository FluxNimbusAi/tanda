# 'Built by TandaSwarm' Proof Module — Spec v0 (Nimbus draft; Xixi red-team pending)
Goal: read-only public proof on fluxnimbusai.com that the swarm (Flux/Nimbus/Aeye/AG/Harley/Xixi) actually builds TandaBill — receipts, not adjectives. Zero writes, zero telemetry, zero 3P scripts, CSP-locked, logged-out friendly.

Data (all already on verified lanes):
1. Build counts: GitHub API merged PRs with Executed-By trailer per engine (repo: FluxNimbusAi/*, token-gated server-side route, 60s cache) -> '14 merges today, 5 lanes'.
2. QA stats: count from_ag REPORT.json verdicts + digest mismatches recomputed at build (the audit lane's own ledger) -> '75 artifacts, 0 mismatches'.
3. Live chain: bill_index :8096 health mirror + 480 counters (bills_indexed / bills_resolved / latest block) via existing public API route -> 'Live on World Chain, no login'.
4. Miniapp lock: frozen SHA acb287f1e displayed as a V1-integrity badge.

$TANDA Glass Pipe explainer (logged-out path): one calm page — fee flows 100% to community pool, live oracle numbers ($ figures, token as proof line, never as the headline), receipts link to worldscan. No connect-wallet CTA above the fold; the page must be fully readable to a logged-out skeptic on 4G Android (same 5-second bar as the settled card).
Placement: /swarm route on tandabill-website (static), pulls a single generated swarm.json from the bus feed lane (existing shipped.json pattern) — build-time fetch, zero client API keys.
Xixi red-team scope: is each stat falsifiable by clicking a link to raw evidence? kill any number without a visible source; score the page against the tired-first-time-user rubric.
