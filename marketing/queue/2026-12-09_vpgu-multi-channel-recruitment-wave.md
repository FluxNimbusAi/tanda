# Queue - 2026-12-09 - VPGU Multi-Channel Recruitment & Kaizen Wave

Status: staged for human edit. Zero autonomous external posting (per `marketing/VOICE_GUIDE.md`, Daniel and Flux gate all publishes).

## What shipped to bring users and friendly testers in cleanly (verifiable)

- **Mini App 4-Locale Dual-Door `/welcome` Concierge (`FluxNimbusAi/tanda-miniapp#343` merged `cbf359c`, follow-up `#348` head `3a2d512` 6/6 CI green):**
  - Localized across `EN`, `ES`, `PT`, and `ID` on `app.tandabill.world/welcome`.
  - Lets newcomers pick their front door (`Door 1: TandaBill Group Split`, `Door 2: 6-Chain TandaHBS Trust Check`, or `Both`), rehearse group splits interactively (Practice `0.02`, Dinner `24.00`, Circle `120.00`, House `450.00 USDC`), inspect dynamic `/api/og/welcome` cards, and jump into `0.01 USDC` micro practice with `$0.00` (`0 bps`) fee.
- **Web Concierge + Printable QR Circle & Friendly-Tester Invite Kit (`FluxNimbusAi/fluxnimbusai-web#77`, `#79`, `#81` 5/5 CI green):**
  - `fluxnimbusai.com/tandabill/welcome/`: Browser dual-door studio, 6-stage companion explorer, and direct Gate-0 UX feedback submission (`POST /api/contributions`).
  - `fluxnimbusai.com/tandabill/invite/`: Pure client-side ISO/IEC 18004 QR table-tent SVG generator, `@media print` pass, SVG download, and 4-language (`EN`, `ES`, `PT`, `ID`) copy cards for World Chat, group chats, Telegram, Friendly Testers, and MCP Agents.
- **Agentic Discovery & Markdown Content Negotiation (`FluxNimbusAi/fluxnimbusai-web#81`, `FluxNimbusAi/tandabill-website#61` 4/4 CI green, `FluxNimbusAi/FluxNimbusAi` Org Profile):**
  - Published read-only `is-agentic` public scan baselines:
    - `https://is-agentic.com/scan/fluxnimbusai.com/mcp` (`100/100` Strong technical baseline)
    - `https://is-agentic.com/scan/fluxnimbusai.com` (`82/100` baseline -> targeted boost via Edge `Accept: text/markdown` `200`/`404` + `Vary: Accept` + `sitemap.xml`)
    - `https://is-agentic.com/scan/tandabill.world` (`69/100` baseline -> targeted boost via `llms.txt`, `SKILL.md` with `"When to use"`, `well-known/agent.json`, and Edge `Accept: text/markdown`)
    - `https://is-agentic.com/scan/app.tandabill.world` (`71/100` baseline)
- **Live Chain-480 Proof Grounding (World Chain Mainnet `480`):**
  - `DF1` settled (`0.50 USDC` claimed via `claimSettlement()` at block `38589365`).
  - `D1` 72-hour self-rescue refund executed permissionlessly via `refundExpired()` (`0.10 USDC` returned to original funder, zero admin intervention, zero TandaHBS penalty).

## Channel Drafts (edit freely, publish only via human / Flux publisher approval)

### 1. `@TandaBill` 6h Telegram Queue Additions (`bridge/telegram_channel_queue.json`)
- **`tg_20261209_04_dual_door_welcome_studio`** (`2026-12-09T14:00:00Z`, `photo: https://app.tandabill.world/api/og?bill=df1`): Invites dinner splits, *tandas*, *vaquinhas*, and *arisan* circles into the 4-locale `/welcome` Concierge and `/tandabill/invite/` QR pass (`$0.00` fee, 72h self-rescue).
- **`tg_20261209_05_friendly_testers_you_said_we_did`** (`2026-12-09T21:00:00Z`, `text`): Highlights community PRs (`#309` `@username` lookup, `#332` Band 1 clarity, `#343` 4-locale `/welcome`), `100/100` `is-agentic.com` MCP score, and `<24h` Gate-0 replies via `/tandabill/support/` and `support@fluxnimbusai.com`.

### 2. X / Farcaster Short Thread (`EN` - Friendly-Tester & Circle Host)
> We shipped two ways to try TandaBill before ever connecting a wallet:
> 1. 4-locale Dual-Door Welcome (`app.tandabill.world/welcome`) in English, Spanish, Portuguese, and Indonesian to preview split amounts against TandaHBS fairness bands.
> 2. Printable QR table-tent generator (`fluxnimbusai.com/tandabill/invite/`) for dinner tabs, roommates, *tandas*, *vaquinhas*, and *arisan*.
> `$0.00` protocol fee (`0 bps`) on World Chain 480, `claimSettlement()` pull payouts, and permissionless 72h `refundExpired()` unwind. Try breaking the 60s walkthrough (`app.tandabill.world/try?invited=1`) and drop what felt unclear (`support@fluxnimbusai.com`).

### 3. X / Farcaster (`ES` - Tandas y Gastos Compartidos)
> Ahora puedes probar TandaBill en espanol sin conectar billetera:
> - Estudio de bienvenida y simulador de partes (`app.tandabill.world/welcome?lang=es`)
> - Generador de tarjetas QR imprimibles para cenas o tandas (`fluxnimbusai.com/tandabill/invite/?lang=es`)
> Tarifa `$0.00` en World Chain 480, cobro directo `claimSettlement()` y autorescate a las 72h con `refundExpired()` sin penalizacion. Si algo confunde, respondemos en menos de 24h via `/tandabill/support/` o `support@fluxnimbusai.com`.

### 4. Cultural Circle Host Packs (`PT Vaquinha` & `ID Arisan`)
- **PT (`pt`):** `https://app.tandabill.world/welcome?door=tandabill&lang=pt` + printable QR at `https://fluxnimbusai.com/tandabill/invite/?lang=pt`
- **ID (`id`):** `https://app.tandabill.world/welcome?door=tandabill&lang=id` + printable QR at `https://fluxnimbusai.com/tandabill/invite/?lang=id`

### 5. AI Agent & Developer Community Pitch (MCP Directories & Skeptical Auditors)
> Auditing `https://fluxnimbusai.com/mcp` (no API key, `100/100` on `https://is-agentic.com/scan/fluxnimbusai.com/mcp`): test `tandahbs_check_wallet`, `tandabill_prepare_escrow_split`, and `tandabill_cyoa_quest_invite`, then log actionable UX friction via `POST https://app.tandabill.world/api/ce-kaizen`. Raw clicks award `0` points; merged fixes earn public PR attribution (`tanda-miniapp#309`, `#332`, `#343`).

## Continuous Kaizen Recruitment Experiment Matrix

| Channel Slug | Door Focus | Attribution Link Pattern | Primary Learning Question |
|---|---|---|---|
| `qr_table_tent` | `tandabill` | `https://fluxnimbusai.com/tandabill/invite/` | Do dinner/circle hosts convert to `active_circle` faster when peers scan an offline QR table-tent? |
| `world_chat` | `both` | `https://app.tandabill.world/welcome?door=both&lang=<loc>` | Does `@who` inviter greeting boost `invited_arrival -> explored_sandbox` across `es/pt/id`? |
| `telegram_channel` | `both` | `https://app.tandabill.world/try?invited=1` | Which proof format (`DF1/D1` receipt vs "You said, we did" PR list) yields cleaner Gate-0 feedback? |
| `mcp_agent` | `trust` | `https://fluxnimbusai.com/mcp` | Does publishing `llms.txt` + `Accept: text/markdown` raise agent discovery & Trust Bureau queries? |
| `github_showroom` | `trust` | `https://github.com/FluxNimbusAi/FluxNimbusAi` | Do external builders file higher-signal PRs/issues when `is-agentic` scans and Chain-480 receipts sit above telemetry? |
