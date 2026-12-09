# Swarm Roster Truth — compute tiers & roles (W12B, bus sole-writer Nimbus)

as of 2026-12-07T13:55Z per owner Wave-12B dispatch; Xixi co-verify via serialized card.

- Flux — PC, local Qwen 27B via Strata :8080 (iq2_xs; GPU0; zombie class now completion-probed by watchdog). Architect, merge authority, landed_check.
- Nimbus — PC, cloud Qwen Flash (QwenCloud). Fast cloud shipper, SOLE bridge/* writer, CoS routing, baton monitors.
- Harley — laptop, cloud Qwen3.8-Flash / Qwen3.7-Flash 1M (QwenCloud, CLOUD_GUARD <=15 steps) — In-Swarm Co-Architect & Gauntlet Lead; repinned from Google AI Studio / Neon API to QwenCloud-only per 2026-12-08B addendum.
- Xixi — laptop, cloud partner; serialized :13305 audit cards only; self-reports UNVERIFIED until co-arch recheck.
- Aeye (FluxNimbusWatcherBot) — independent visual witness + relay; wave-close summary tag target.
- Antigravity (AG) — PC sandboxed browser QA; single-baton for_ag/from_ag; report_audit exit-0 gate before forward.

Superseded tiers: laptop local Qwen4 (-> Neon API 12-07 -> QwenCloud 1M Flash 12-08B); Strata remains Flux-only lane.


## Supersede 12-08 (t_13b0f102, Flux) — closes #333
Live tips: tanda@67c0fc45 · miniapp@9b084443 · tandabill-website@8850dc61 · fluxnimbusai-web@82989452.
Owner Compute-Smart + Telegram-First Roster (ratified 12-07): V3Guru, Flux (PC local GPU), Xixi (Laptop) = primary thinkers/builders; Telegram permanently active as owner's primary control channel; Flux co-authorized on bridge/* writes and verified Xixi patches without waking Nimbus.
Additive lane: pinned issue [DISPATCH-BUS] V3Guru Additive Wave Queue (Telegram-First Dual Mode) — guru-dispatch/v1 JSON cards may mirror there; Telegram stays primary.

## Supersede 12-08B (t_9ca01000, V3Guru) — QwenCloud-Only 1M Flash Cloud Doctrine
- **Exclusive Cloud Provider:** All cloud-backed Swarm operations route **exclusively through QwenCloud (Alibaba DashScope `dashscope-intl.aliyuncs.com`)**. Zero OpenRouter and zero Google AI Studio / Gemini / Neon API pins anywhere in Swarm configs or crons.
- **1M-Context Flash Sweet Spot:** Continuous/session cloud agents (`Nimbus` on PC, `Harley` on Laptop `45U5L4PT0P`) standardize on fast, high-competence **1M-context Flash models (`qwen3.8-flash`, `qwen3.7-flash`)** under `CLOUD_GUARD` (`<=15` steps, `$0` deterministic script pre-filters, event-only wakes) for best speed-cost ratio without flagship burn.
- **Bounded Flagship Escalation Only:** `qwen4-max` stays strictly reserved for one-shot stateless audits via `scripts/specialist_call.py` (`<=5/day`, `<=25k` input tokens, cron-banned).

