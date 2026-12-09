# Swarm Roster Truth — compute tiers & roles (W12B, bus sole-writer Nimbus)

as of 2026-12-07T13:55Z per owner Wave-12B dispatch; Xixi co-verify via serialized card.

- Flux — PC, local Qwen 27B via Strata :8080 (iq2_xs; GPU0; zombie class now completion-probed by watchdog). Architect, merge authority, landed_check.
- Nimbus — PC, cloud Qwen Flash (QwenCloud). Fast cloud shipper, SOLE bridge/* writer, CoS routing, baton monitors.
- Harley — laptop, Alibaba / QwenCloud `qwen3.7-plus` (`1M` context, `131K` max output, reasoning + tools + vision + structured output, `--global`, `CLOUD_GUARD <=15` steps) — In-Swarm Co-Architect & Gauntlet Lead; repinned from Google AI Studio / Neon API to Alibaba QwenCloud per 2026-12-08B addendum.
- Xixi — laptop, local `Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` via custom `http://127.0.0.1:13305/api/v1` (`65K` context, `$0` local compute, `0` local crons).
- Aeye (FluxNimbusWatcherBot) — independent visual witness + relay; wave-close summary tag target.
- Antigravity (AG) — PC sandboxed browser QA; single-baton for_ag/from_ag; report_audit exit-0 gate before forward.

Superseded tiers: laptop local Qwen4 legacy wrapper (-> Neon API 12-07 -> dedicated Xixi local `Qwen4-35B-A3B-GGUF` `:13305` + Harley Alibaba `qwen3.7-plus` `1M` 12-08B); Strata `:8080` remains Flux-only lane.


## Supersede 12-08 (t_13b0f102, Flux) — closes #333
Live tips: tanda@67c0fc45 · miniapp@9b084443 · tandabill-website@8850dc61 · fluxnimbusai-web@82989452.
Owner Compute-Smart + Telegram-First Roster (ratified 12-07): V3Guru, Flux (PC local GPU), Xixi (Laptop) = primary thinkers/builders; Telegram permanently active as owner's primary control channel; Flux co-authorized on bridge/* writes and verified Xixi patches without waking Nimbus.
Additive lane: pinned issue [DISPATCH-BUS] V3Guru Additive Wave Queue (Telegram-First Dual Mode) — guru-dispatch/v1 JSON cards may mirror there; Telegram stays primary.

## Supersede 12-08B (t_9ca01006, V3Guru) — QwenCloud-Only + Dedicated Local Laptop Split
- **Two Dedicated `$0` Local Daily Engines (Zero Contention):**
  - PC (`Flux`): Local Qwen 27B via Strata `:8080`.
  - Laptop (`Xixi`): Dedicated local `Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` on `http://127.0.0.1:13305/api/v1` (`65K` context, `0` local crons). Do NOT share `:13305` with `Harley` so `Xixi` keeps uncontended local throughput.
- **Exclusive Cloud Provider (Alibaba / QwenCloud Only):** All cloud-backed Swarm operations route **exclusively through Alibaba / QwenCloud** (`dashscope-intl.aliyuncs.com`). Zero OpenRouter and zero Google AI Studio / Gemini / Neon API pins anywhere in Swarm configs or crons.
- **Cloud Sweet-Spot Assignments (`CLOUD_GUARD <=15` steps, event-only wakes, `$0` pre-filters):**
  - `Nimbus` (PC): `qwen3.8-flash` (`1M` context sweet spot).
  - `Harley` (Laptop `45U5L4PT0P`): `qwen3.7-plus` (`1M` context, `131,072` max output, `reasoning + tools + vision + structured output`, persisted via `--global`) — chosen over sharing `:13305` `qwen4-max/a3b` so Laptop audits keep independent `1M`-context vision & reasoning without slowing `Xixi`'s local GPU.
- **Bounded Flagship Escalation Only:** `qwen4-max` stays strictly reserved for one-shot stateless audits via `scripts/specialist_call.py` (`<=5/day`, `<=25k` input tokens, cron-banned).


