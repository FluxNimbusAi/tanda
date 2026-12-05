# DOMAIN → REPO → VERCEL TRUTH MAP (owner guardrail 3, 2026-12-05)

Verified live 2026-12-05 00:2xZ by Nimbus (HTTP probes + repo listings + deploy URLs).
Rule: before ANY site merge, confirm the target row here. Two "Under Construction" sightings
were reconciled by this map — they were different projects.

| Domain / URL | Repo (GitHub) | Vercel project | Canonical role | State |
|---|---|---|---|---|
| app.tandabill.world (+ /explorer /create /profile /api/*) | FluxNimbusAi/tanda-miniapp | tanda-miniapp | THE PRODUCT. World review tests this. main FROZEN during awaiting_review (label review-freeze) | awaiting_review; served from cadb1a1+ |
| tandabill.world + www.tandabill.world | **FluxNimbusAi/tandabill-website** | tandabill-website | Apex MARKETING (crown jewel). Current prod = Nov-30 build containing Sepolia-era copy (11×sepolia/6×4801/5×testnet strings, ZERO "under construction") — crown-jewel PR in flight | P0 refresh in progress |
| fluxnimbusai.com | FluxNimbusAi/fluxnimbusai-web | fluxnimbusai-web | Studio home + product pages: /tandabill/faq (live), /tandabill/rewards (live), /tandabill/ hub (404 → PR in flight) | healthy |
| fluxnimbusai.com/tandabill/ | FluxNimbusAi/fluxnimbusai-web | fluxnimbusai-web | Product hub page — MISSING (404), builder dispatched, gate: rotation watchdog will alert until merged | PR pending |
| agentmail-receiver.vercel.app | FluxNimbusAi/agentmail-receiver | agentmail-receiver | Internal feedback pipe (not a public site) | live |
| github.com/FluxNimbusAi org README | FluxNimbusAi/FluxNimbusAi | n/a (GitHub) | Portfolio showroom; weekly telemetry cron (glassbox-weekly-telemetry) | live |

Non-web repos for clarity: tanda (swarm docs/bridge/proofs — bus lane), provenance-gate, Strata,
strata-field-notes, swarm-approvals, worldapp-recon, py-* (not sites; no domain).

## Sighting reconciliation
- Flux saw "Under Construction" on tandabill.world — current tandabill-website build contains ZERO
  such string; likely a stale edge cache or the pre-Nov-30 build. Either way the crown-jewel PR
  replaces the whole page.
- Nimbus saw the web root because tandabill.world and fluxnimbusai.com are DIFFERENT Vercel
  projects serving DIFFERENT repos — never assume one root index.html serves both.

## Merge law derived from this map
1. Site fix → touch ONLY the repo in its row.
2. tandabill-website + fluxnimbusai-web merges are UNFROZEN (marketing, not the reviewed app).
3. tanda-miniapp main = FROZEN until World verdict (real defects / reviewer requests only, Flux gate).
4. Rotation watchdog (cron 05b12a1cb922, 09:07 EST daily) + weekly Lighthouse lane enforce this map.
