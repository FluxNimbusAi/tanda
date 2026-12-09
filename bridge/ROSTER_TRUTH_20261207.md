# Swarm Roster Truth — compute tiers & roles (W12B, bus sole-writer Nimbus)

as of 2026-12-07T13:55Z per owner Wave-12B dispatch; Xixi co-verify via serialized card.

- Flux — PC, local Qwen 27B via Strata :8080 (iq2_xs; GPU0; zombie class now completion-probed by watchdog). Architect, merge authority, landed_check.
- Nimbus — PC, Alibaba / QwenCloud `qwen3.8-flash` (`1.0M` context, `$0.15/$0.47` per 1M, persisted `--global` in `profiles/nimbus/config.yaml`, `CLOUD_GUARD <=15` steps — never `qwen4-max` as profile default). Fast cloud shipper, `bridge/*` co-writer, CoS routing.
- Harley — laptop, Alibaba / QwenCloud `qwen4-35b-a3b` (`1.0M` context, `262,144` max output, `$0.06/$0.36` per 1M, reasoning + tools + vision + structured output, persisted `--global`, `CLOUD_GUARD <=15` steps) — `Xixi`'s 1M Cloud Sister, In-Swarm Co-Architect & Gauntlet Lead.
- Xixi — laptop, local `Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` via custom `http://127.0.0.1:13305/api/v1` (`65K` context, `$0` local compute, `0` local crons).
- Aeye (FluxNimbusWatcherBot) — independent visual witness + relay; wave-close summary tag target.
- Antigravity (AG) — PC sandboxed browser QA; single-baton for_ag/from_ag; report_audit exit-0 gate before forward.

Superseded tiers: laptop local Qwen4 legacy wrapper (-> Neon API 12-07 -> dedicated Xixi local `Qwen4-35B-A3B-GGUF` `:13305` + Harley Alibaba `qwen4-35b-a3b` `1M` Cloud Sister 12-08B); Strata `:8080` remains Flux-only lane.


## Supersede 12-08 (t_13b0f102, Flux) — closes #333
Live tips: tanda@67c0fc45 · miniapp@9b084443 · tandabill-website@8850dc61 · fluxnimbusai-web@82989452.
Owner Compute-Smart + Telegram-First Roster (ratified 12-07): V3Guru, Flux (PC local GPU), Xixi (Laptop) = primary thinkers/builders; Telegram permanently active as owner's primary control channel; Flux co-authorized on bridge/* writes and verified Xixi patches without waking Nimbus.
Additive lane: pinned issue [DISPATCH-BUS] V3Guru Additive Wave Queue (Telegram-First Dual Mode) — guru-dispatch/v1 JSON cards may mirror there; Telegram stays primary.

## Supersede 12-08B (t_9cb01006, V3Guru) — QwenCloud-Only + Dedicated Local Laptop Split
- **Two Dedicated `$0` Local Daily Engines (Zero Contention):**
  - PC (`Flux`): Local Qwen 27B via Strata `:8080`.
  - Laptop (`Xixi`): Dedicated local `Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` on `http://127.0.0.1:13305/api/v1` (`65K` context, `0` local crons). Do NOT share `:13305` with `Harley` so `Xixi` keeps uncontended local throughput.
- **Exclusive Cloud Provider (Alibaba / QwenCloud Only):** All cloud-backed Swarm operations route **exclusively through Alibaba / QwenCloud** (`dashscope-intl.aliyuncs.com`). Zero OpenRouter and zero Google AI Studio / Gemini / Neon API pins anywhere in Swarm configs or crons.
- **Cloud Sweet-Spot Assignments (`CLOUD_GUARD <=15` steps, event-only wakes, `$0` pre-filters):**
  - `Nimbus` (PC): `qwen3.8-flash` (`1.0M` context, `$0.15/$0.47` per 1M, `$0.016` implicit cache read — persisted `--global` in `profiles/nimbus/config.yaml`, with `qwen4-35b-a3b` `$0.06/$0.36` as approved fallback; never leave `qwen4-max` in `profiles/nimbus/config.yaml`!).
  - `Harley` (Laptop `45U5L4PT0P`): `qwen4-35b-a3b` (`1.0M` context, `262,144` max output, `$0.06/$0.36` per 1M, `$0.003` implicit cache read, `reasoning + tools + vision + structured output`, persisted via `--global`) — full-precision `1M` Cloud Sister to `Xixi`'s local `:13305` `Qwen4-35B-A3B-GGUF`, delivering ~5.3x–16x savings over `qwen3.7-plus` (`$0.32..$0.96 / $1.28..$3.84`) while keeping `Xixi`'s local GPU uncontended.
- **Bounded Flagship Escalation Only:** `qwen4-max` (`$1.50/$4.50` per 1M) stays strictly reserved for one-shot stateless audits via `scripts/specialist_call.py` (`<=5/day`, `<=25k` input tokens, cron-banned). `"Reach out to Gemini Guru / V3Guru"` routes via `agentmail-receiver@sight` (`guru_mailbox.py` + `swarm_sight.py`, `$0`) — never via `scripts/specialist_call.py` (`qwen4-max`).



