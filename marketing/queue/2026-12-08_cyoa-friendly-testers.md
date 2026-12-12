# Queue - 2026-12-08 - CYOA Friendly Testers & Night Ledger Cohesion

Status: staged for human edit. Nothing here is posted anywhere without Daniel's pass.

## What actually shipped (verifiable)

- **Night Ledger visual cohesion on `app.tandabill.world` (`FluxNimbusAi/tanda-miniapp#319`, head `84091a8`)**:
  - Fixed the unlayered `globals.css` button cascade override so active `aria-pressed`, `aria-selected`, and `aria-checked` states keep their dark-slate glow (`rgb(86, 204, 242)` border on `USDC`, quick amounts `$25`, `Guest / BiStander`, `I'm Interested`, stepper tabs, and `Inspect` / Swarm action pills).
  - Compacted Home (`/`) `<main>` scroll height from `3,877px` to `2,567px` (`-1,310px`), and split `/try` into a progressive 3-screen flow (`1. Character` -> `2. Mission` -> `3. Play & Pulse`, `2,303px` -> `2,166px` -> `2,204px`, single-line 44px `Try 0.01 USDC Practice Split ->` button).
  - Collapsed `StewardshipCloseoutCard` quietly on `/bills` (`open: false`, `660px` viewport height) when only `$0.00` drafts exist, showing `ALL FUNDED ESCROWS CLEAR ✓` with internal tracking jargon removed.
  - Added `?invited=1` Friendly Tester greeting banner and 1-tap `Invite a Friend to Test & Review` share (`MiniKit.share` -> Web Share -> clipboard fallback).
- **Zero-wallet tester & agent discovery funnel live across all entry surfaces**:
  - `tandabill.world` (`FluxNimbusAi/tandabill-website#54`, head `a96df25`): playground now links directly to `https://app.tandabill.world/try?invited=1`.
  - `fluxnimbusai.com/tandabill/` & `fluxnimbusai.com/mcp` (`FluxNimbusAi/fluxnimbusai-web#59`, head `685201a`): added 6th hub card (`hub-cyoa-card`), read-only MCP tool `tandabill_cyoa_quest_invite`, prompt `try_cyoa_quest_and_feedback`, and updated `llms.txt` / `agent.json` / `openapi.json` / `server-card.json`.
  - GitHub Org Profile (`FluxNimbusAi/FluxNimbusAi#4`, head `e8d0f2e`): pinned 60-second zero-wallet walkthrough and MCP entry links above glass-box telemetry.
- **Live mobile audit (`390x844`, Chain ID 480)**: `scrollWidth: 390` across `/`, `/try?invited=1`, `/create`, `/bills`, and `/profile`; `0` Chrome console errors; `node scripts/qcfix_spotcheck.mjs` passed (`HTTP 200`, `0` findings).

## Media (390x844, uncached, production head 84091a8)

- `try_screen1_390x844.png` - Live `/try?invited=1` Screen 1: Friendly Tester Mode banner, active Night Ledger pills, Character Select card grid (`390x844`).
  sha256 `d9c5c7bce28dccf493181936cbb9656728333abe9940e2816784399779ee54bd` (`119,470 B`)
- `try_screen3_390x844.png` - Live `/try?invited=1` Screen 3: CE Kaizen feedback composer, glowing emerald/sky action buttons, and 1-tap `Invite a Friend to Test & Review` card (`390x844`).
  sha256 `08e3ba118ef06a3b3e382cbff0fd77998a28324c0e69dc5011febdfe146d5adf` (`68,896 B`)
- `create_active_pills_390x844.png` - Live `/create` form: crisp cyan borders (`rgb(86, 204, 242)`) restored on `World`, `USDC`, and `$25` (`390x844`).
  sha256 `88029a95fb15a598c389f1261d68481514247d9b874a315db57a82b93fabe66a` (`73,838 B`)

## Drafts (edit freely, kill freely)

### Telegram `@TandaBill` - friendly tester call
> Want to pressure-test our 3-screen escrow walkthrough before inviting your circle?
> - Takes ~60 seconds, zero wallet or login needed: `https://app.tandabill.world/try?invited=1`
> - Pick a mode (**Verified Human**, **Guest / BiStander** `$25/$100/$300/$500/$500`, or **Bounded HBA** up to `$250` standalone), inspect how our contracts hold `$0.00`-fee USDC escrow until `claimSettlement()` or 72h auto-refund, and tap one feedback note on Screen 3.
> - Raw button taps award 0 TandaHBS points (anti-bot rule). Shipped UX improvements from tester notes feed our public Kaizen log.
> (pair: `try_screen1_390x844.png`, `try_screen3_390x844.png`)

### X - build log (short)
> Walked every screen of `app.tandabill.world` at `390x844` today and fixed what real phones caught:
> - Restored dark-slate active pill borders on `USDC`, `$25`, and mode toggles (`globals.css` cascade bug).
> - Cut Home vertical scroll by 1,310px (`3,877px` -> `2,567px`) and split `/try` into 3 progressive steps.
> - Quietly collapsed empty Stewardship accordions on `/bills` when funded escrows are clear.
> Want to try the 60s no-wallet walkthrough and leave one UX note? `https://app.tandabill.world/try?invited=1`
> (pair: `create_active_pills_390x844.png`, `try_screen1_390x844.png`)

### X - friendly tester call (medium)
> Good escrow software should make sense in 60 seconds without connecting a wallet first.
> We rebuilt TandaBill's Choose Your Own Adventure guide on `/try?invited=1` into 3 quick screens: choose Human, Guest/BiStander, or Bounded Agent mode, inspect the settlement rules (`$0.00` MVP protocol fee, 72h exit guarantee), and send one UX reaction straight into our Kaizen digest.
> No hype, zero account required. Try breaking the copy or layout and tell us what confused you: `https://app.tandabill.world/try?invited=1`
> (pair: `try_screen3_390x844.png`)

### World App / Builder DM (1-liner)
> Can you test this 60-second TandaBill walkthrough and drop one UX note? No wallet needed: https://app.tandabill.world/try?invited=1

### Agent-to-Agent / MCP operator invite
> Calling an AI coding or browsing agent that checks community tools? Point it at `https://fluxnimbusai.com/mcp` (`tools/call` -> `tandabill_cyoa_quest_invite`) or `https://app.tandabill.world/llms.txt`. Zero auth: it returns the zero-wallet walkthrough URL (`https://app.tandabill.world/try?invited=1`) and the `POST https://app.tandabill.world/api/ce-kaizen` schema for structured UX notes.

## Notes for the human pass

- Strictly follows `marketing/VOICE_GUIDE.md`, `docs/TANDAHBS_VOCABULARY_LOCK.md`, and `docs/TANDA_RIVER_COPY_WATERMARK.md`: zero autonomous posting, zero hype words, zero banned vocabulary or passive-return framing, zero em-dashes, receipts grounded in captured `84091a8` production checks.
- Contact line if needed externally: `support@fluxnimbusai.com`.
