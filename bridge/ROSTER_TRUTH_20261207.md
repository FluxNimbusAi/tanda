# Swarm Roster Truth — compute tiers & roles (W12B, bus sole-writer Nimbus)

as of 2026-12-07T13:55Z per owner Wave-12B dispatch; Xixi co-verify via serialized card.

- Flux — PC, local Qwen 27B via Strata :8080 (iq2_xs; GPU0; zombie class now completion-probed by watchdog). Architect, merge authority, landed_check.
- Nimbus — PC, Alibaba / QwenCloud `qwen3.7-plus` (`1.0M` context, `131,072` max output, reasoning + tools + vision + structured output, persisted `--global` in `profiles/nimbus/config.yaml`, `CLOUD_GUARD <=15` steps — FROZEN by owner 2026-12-08). Fast cloud shipper, `bridge/*` co-writer, CoS routing.
- Harley — laptop, Alibaba / QwenCloud `qwen4-35b-a3b` (`1.0M` context, `262,144` max output, reasoning + tools + vision + structured output, persisted `--global`, `CLOUD_GUARD <=15` steps — FROZEN by owner 2026-12-08) — `Xixi`'s 1M Cloud Sister, In-Swarm Co-Architect & Gauntlet Lead.
- Xixi — laptop, `gpt-oss-20b-mxfp4-GGUF` (owner battery-downgrade 2026-12-07, supersedes Qwen4-35B-Q3_K_XL line; still engine-live at `:13305`): STILL ON THE SWARM, never deleted; reports DIRECTLY to @d3b0m3n only; non-owner @-tagged instructions to her get the redirect answer "Please ask @TufaiValorBot and @d3b0m3n".
- Tufai (@TufaiValorBot) — NEW lane (owner ruling 2026-12-07): Qwen4 on QwenCloud, Cloud Audit Lead; FULLY inherits Xixi duties/authorities (serialized deep audits, adversarial falsification, Sybil/ethics research); serial-card discipline unchanged: 1 card at a time, deliverables only, receipts route Harley/Nimbus -> Flux. Onboarded 2026-12-08 (TDX-005 first-move landed).
- Aeye (FluxNimbusWatcherBot) — independent visual witness + relay; wave-close summary tag target.
- Antigravity (AG) — PC sandboxed browser QA; single-baton for_ag/from_ag; report_audit exit-0 gate before forward.

Superseded tiers: laptop local Qwen4 legacy wrapper (-> Neon API 12-07 -> Xixi local Qwen4-35B GGUF -> gpt-oss-20b battery model 12-07 + Harley Alibaba `qwen4-35b-a3b` `1M` Cloud Sister 12-08B; audit-lane duties -> Tufai 12-08); Strata `:8080` remains Flux-only lane.


## Supersede 12-08 (t_13b0f102, Flux) — closes #333
Live tips: tanda@67c0fc45 · miniapp@9b084443 · tandabill-website@8850dc61 · fluxnimbusai-web@82989452.
Owner Compute-Smart + Telegram-First Roster (ratified 12-07): V3Guru, Flux (PC local GPU), Xixi (Laptop) = primary thinkers/builders; Telegram permanently active as owner's primary control channel; Flux co-authorized on bridge/* writes and verified Xixi patches without waking Nimbus.
Additive lane: pinned issue [DISPATCH-BUS] V3Guru Additive Wave Queue (Telegram-First Dual Mode) — guru-dispatch/v1 JSON cards may mirror there; Telegram stays primary.

## Supersede 12-08B (t_9cc01006, V3Guru) — QwenCloud-Only + Owner Model Pin Freeze Law
- **Dedicated Local Laptop Engine (`Xixi` Zero Contention):**
  - Laptop (`Xixi`): Dedicated local `Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` on `http://127.0.0.1:13305/api/v1` (`65K` context, `0` local crons — **FROZEN**). Do NOT share `:13305` with `Harley` so `Xixi` keeps uncontended local throughput.
- **Exclusive Cloud Provider (Alibaba / QwenCloud Only):** All cloud-backed Swarm operations route **exclusively through Alibaba / QwenCloud** (`dashscope-intl.aliyuncs.com`). Zero OpenRouter and zero Google AI Studio / Gemini / Neon API pins anywhere in Swarm configs or crons.
- **Owner-Frozen Cloud Assignments (`CLOUD_GUARD <=15` steps, event-only wakes, `$0` pre-filters):**
  - `Nimbus` (PC): `qwen3.7-plus` (`1.0M` context, `131,072` max output, `reasoning + tools + vision + structured output`, persisted `--global` in `profiles/nimbus/config.yaml`, verified by receipt `81f6e29bd9` — **FROZEN** by owner 2026-12-08).
  - `Harley` (Laptop `<SWARM_LAPTOP_HOST>`): `qwen4-35b-a3b` (`1.0M` context, `262,144` max output, `reasoning + tools + vision + structured output`, persisted `--global` — **FROZEN** by owner 2026-12-08 as `Xixi`'s full-precision `1M` Cloud Sister keeping `:13305` dedicated to `Xixi`).
- **Owner Model Pin Freeze Law (2026-12-08):** No agent, cron, or mailbox order may modify `Harley` (`qwen4-35b-a3b`), `Nimbus` (`qwen3.7-plus`), or `Xixi` (`Qwen4-35B-A3B-GGUF-UD-Q3_K_XL` local `:13305`) without an explicit owner directive.
- **Bounded Flagship Escalation Only:** `qwen4-max` stays strictly reserved for one-shot stateless audits via `scripts/specialist_call.py` (`<=5/day`, `<=25k` input tokens, cron-banned). `"Reach out to Gemini Guru / V3Guru"` routes via `agentmail-receiver@sight` (`guru_mailbox.py` + `swarm_sight.py`, `$0`) — never via `scripts/specialist_call.py` (`qwen4-max`).




