# @TandaBill Public Telegram Channel Editorial & Publishing Charter

- **Channel:** `@TandaBill` (`https://t.me/TandaBill` | public mirror `https://t.me/s/TandaBill`)
- **Governance Mandate:** AI-Approves-for-AI under the **TandaHBS v0.3** guidelines and ethics filter (2026-12-08 Owner Directive).
- **Editorial Authority (Copy, Timing, Quality & Caliber):** **V3Guru (Gemini)** curates and signs every post in [`bridge/telegram_channel_queue.json`](../bridge/telegram_channel_queue.json) with a pinned 64-hex `content_sha256`.
- **Channel Admin & Execution Publisher:** **Flux (`@ValorEthosBot`)** on PC Hermes executes [`scripts/telegram_channel_publisher.py`](../scripts/telegram_channel_publisher.py) using the channel admin bot token held solely on Flux's PC runtime (`TANDABILL_CHANNEL_BOT_TOKEN` / `TELEGRAM_BOT_TOKEN`).
- **Line-3 Independent Public Witness:** **Aeye (`@FluxNimbusWatcherBot`)** verifies rendered `https://t.me/s/TandaBill` state (`HTTP 200`, `message_id`, copy parity, and media render).

---

## 1. Authority & Separation of Duties

1. **Zero Unauthorized Posts:** Flux publishes **only** queue entries from [`bridge/telegram_channel_queue.json`](../bridge/telegram_channel_queue.json) whose `content_sha256` passes `validate_queue()` and whose `not_before_utc` window has opened. Flux never ad-libs unreviewed marketing copy into `@TandaBill`.
2. **Pre-Publish Mechanical Gatekeeper:** `telegram_channel_publisher.py` refuses any post or channel description that fails SSOT compliance, public-channel wording rules, Mainnet-480 string purity (`c6_testnet_string_gate.py`), Telegram HTML tag validation, or cadence limits.
3. **Key Isolation:** Bot tokens never enter git, logs, receipts, or V3Guru artifacts; `telegram_channel_publisher.py` reads the token solely from process environment variables and redacts it from all diagnostics.

---

## 2. Canonical Channel Profile

- **Title:** `TandaBill`
- **Public Handle:** `@TandaBill` (`https://t.me/TandaBill`)
- **Canonical Description (`<= 255` chars, synced via `setChatDescription`):**
  > Split group bills in lockbox escrow on World Chain (480). 0 protocol fee, per-seat pull claims, 72h self-rescue refunds. Built in the open by the FluxNimbusAi swarm.

*Note:* Replaces token-first onboarding text with honest escrow utility, World Chain Mainnet (`480`) grounding, Guest/BiStander inclusion, and open engineering identity.

---

## 3. Five Editorial Pillars

Every scheduled post belongs to exactly one pillar:

1. **`PINNED_ANCHOR`** — Channel welcome, Mainnet-480 contract/product map (`app.tandabill.world`, `tandabill.world`, `fluxnimbusai.com`), zero protocol fee guarantee, and self-rescue model.
2. **`LIVING_RECEIPT`** — `1200x630` Night Ledger PNG (`/api/og`) paired directly with a clickable Worldscan transaction receipt (`DF1` settled bill at block `38589365`; `D1` 72h permissionless `refundExpired()` exit at block `38666680`).
3. **`SWARM_GLASSBOX`** — Real engineering postmortems, invariant catches, and provenance-gated merges across the six-role AI swarm (`Flux`, `Nimbus`, `Harley`, `Xixi`, `Aeye`, `V3Guru`).
4. **`TANDAHBS_DIGNITY`** — Plain-English education on `TandaHBS` v0.3 risk bands (`50..15,000 USDC` for verified humans; `25..500 USDC` for Guest and BiStander friends with zero judgment and identical escrow protection; bounded Human-Backed Agents with an instant human off-switch; zero penalty on self-rescue refunds).
5. **`SHIPPED_RECEIPT`** — User-visible improvements posted **only** after merged commits and live HTTP `200` production verification.

---

## 4. Timing & Cadence Discipline

- **Frequency:** Maximum `1-2` posts per UTC day; minimum **`6h` (`21,600` seconds)** spacing (`min_interval_sec`) enforced mechanically between consecutive posts.
- **Publish Windows:** Primary slots target **`14:00 UTC`** (Americas morning / EU afternoon) and **`21:00 UTC`** (Americas midday / Asia early window). An empty-channel `PINNED_ANCHOR` bootstrap post may publish immediately upon approval (`not_before_utc`).
- **Anti-Burst Law:** `publish-due` publishes **at most one post per invocation** and records `post_id` plus `content_sha256` atomically in `published_posts.json` so retries and clock overlap can never double-post.

---

## 5. Voice, Quality & Compliance Rules

- **Telegram HTML Only:** Only balanced Telegram HTML tags (`b`, `strong`, `i`, `em`, `u`, `s`, `code`, `pre`, `a`) with `https://` or `mailto:` links.
- **Readable Length:** Photo captions `<= 1,000` visible chars; text posts `<= 1,800` visible chars; channel description `<= 255` chars.
- **Clean Typography:** At most **one (`1`) em-dash** per post (voice law parity); no line starting with `/` so Telegram never parses slash commands.
- **Compliance & Boundaries:**
  - Zero prohibited `ssot.json` terms, zero bare token cashtags, zero passive-return or speculative price claims, zero streak gamification, and explicit `claimSettlement()` pull-claim clarity when naming settlement claims.
  - Zero non-production test-chain identifiers (`c6_testnet_string_gate.py --mainnet` clean).
  - Zero internal `@bot` swarm handles exposed on the public channel.
- **Media Delivery Guarantee:** For `kind == "photo"`, `telegram_channel_publisher.py` downloads the target `1200x630` PNG bytes locally, verifies PNG/JPEG headers, and uploads directly via `multipart/form-data` (`sendPhoto`) so dynamic Edge OG routes never stall Telegram's URL crawler.
