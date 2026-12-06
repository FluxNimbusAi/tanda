# V2/V3 COLD-TEST FRICTION LEDGER — 7 items, Guru firsthand 15 screenshots (2026-12-06)
Source: d3b0m3n live cold-receiver run on World Chain 480 production. Status column = swarm disposition.
Every fix claimed by V3Guru bundle bus-v3-flagship-drop (commit 8bd65c67; flagship bc11a6d5, rewards fb8a4c2c, bundle 5162c2a3) — intake-gated, none VERIFIED until bundle lands on bus.

| # | Friction | Surface | Ledger disposition |
|---|---|---|---|
| F1 | Zero push/notification on invite | World App notify path | V3 bundle claims fix — intake verify: invite emits native notify; interim: copy directs sharer to send link manually (link IS the notify path, documented in FAQ) |
| F2 | Legacy Fusion $TANDA send/trade broken (invalid_token/simulation_failed) | wallet/token surface | CONSISTENT with forensic verdict: no $TANDA contract exists (REBUILD approved, 17da1ae5). Broken-by-nonexistence, not bug. Post-canonical-deploy this resolves; interim copy must never invite $TANDA sends (watermark doc enforcement) |
| F3 | Raw initiateSettlement / 'Failed to verify' confusion | app chrome | V3 calm-canvas law C-series/B3 — intake verify strings gone from glance zone |
| F4 | No visible HBS score / safety ranking badge | bill chrome | Trust bands v0.3 spec (bc49d4242) is the contract; V3Guru 5-band calculator is the render — gate on bands doc compliance (PSTI invariants) |
| F5 | No in-bill friend chat / one-tap ping | social layer | NO swarm surface today (V1 frozen, no messaging rails) → backlog card, do not let V3 copy imply chat exists (compliance-trap class) |
| F6 | Explorer rejects @handle search | worldscan UX | THIRD-PARTY surface (Alchemy explorer) — not fixable in repo; workaround docs: canonical deep-links already use raw addresses; consider @handle→address resolver in /proofs lane |
| F7 | No multichain visibility beyond 480 | site + app | BY DESIGN per §2 phased rollout law (480 canonical first, satellites behind audits) — copy must state roadmap honestly, never imply live multichain |

Intake checklist (runs when bundle lands): recompute 3 shas -> zero-sink scan -> claim-law vs memo 0a09284a0 -> band-caps vs bc49d4242 table -> F1-F7 status flips here -> rewards-v3 deploy to tandabill/rewards (legacy 3-band model replaced by TandaHBS v0.3) -> flagship staged on V2/V3 feature branch only (`tanda-miniapp@main` frozen `ccf0a9c52`).
