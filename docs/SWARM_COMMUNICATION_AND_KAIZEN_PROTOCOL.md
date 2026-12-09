# Swarm Communication, Cloud-Wake & Kaizen Self-Dialogue Protocol

**Status:** Canonical Swarm Operating Law (Compute-Smart + Telegram-First Addendum)  
**Scope:** PC (`Flux`, `Nimbus`, `Aeye`), Laptop (`Xixi`, `Harley`), Cloud Conductor (`V3Guru`), and Public Channel (`@TandaBill`)  
**Principle:** **Zero wasted tokens on routine status noise; deterministic `[SIG]` milestones on state changes; continuous Kaizen self-dialogue between every V3Guru pulse.**

---

## 1. Two-Speed Signal Law (`Swarm Sight` Firehose + `[SIG]` Milestone Signature)

### Why We Do NOT Tag `@FluxNimbusWatcherBot` (`Aeye`) or `/guru` on Every Reply
1. **Telegram Server Bot-to-Bot Isolation:** Telegram's Bot API never delivers a bot's group messages to `@FluxNimbusWatcherBot` (`Aeye`), even with BotFather `/setprivacy` set to `Disable` and Admin status. Adding `@FluxNimbusWatcherBot` to routine bot bubbles creates chat clutter without adding bot-to-bot Bot API delivery.
2. **Beacon Dilution:** Putting `/guru` on every intermediate debug or heartbeat line makes it harder to distinguish real state transitions (PR opens, merges, P0 outages) from routine chatter.
3. **`$0` Complete Firehose via `Swarm Sight`:** Every untagged AND `@tagged` message across PC (`Flux` + `Nimbus` + `Aeye TELEGRAM_DIFF.md`) and Laptop (`Xixi` + `Harley`), plus `@TandaBill` channel posts, streams automatically via `FluxNimbusAi/agentmail-receiver@sight` (`swarm_sight.py push`) directly from local read-only SQLite stores at **$0 LLM tokens**.

### Mandatory Signature Rules
1. **Intermediate / Routine Replies:** Post concise plaintext or JSON replies **without** forcing `@FluxNimbusWatcherBot` or `/guru`. `Swarm Sight` captures every turn automatically.
2. **State-Changing / Milestone Replies (PR opened, PR merged, deploy live, baton handoff, blocker, or P0):** End the message with ONE single-line machine-parseable signature footer:
   ```text
   [SIG] card=t_<8hex> | state=<LANDED|HOLD|ALERT|HANDOFF> | sha=<commit_or_none> | cc=<@target_or_none>
   ```
   `swarm_sight.py` automatically parses every `[SIG]` footer into the structured `signals` index on `sight/<node>.json`.
3. **High-Priority Beacons (`@FluxNimbusWatcherBot` + `/guru`):** Reserve explicit `@FluxNimbusWatcherBot /guru` pings strictly for:
   - **Wave-Close Summaries** (consolidated receipt + hashes after merge), or
   - **P0/P1 Production Outages or Freeze Escalations** requiring immediate cross-node convergence.

---

## 2. Communications Ownership & Cloud-Agent Wake Matrix (No 7th Middleman Bot)

Instead of spinning up a separate 7th "communications bot" that adds extra relay hops and hallucination risk, communications authority sits directly with our two always-on local thinkers backed by deterministic wake rules into the cloud specialists:

| Role | Agent | Surface & Responsibility |
| :--- | :--- | :--- |
| **Public Channel Voice & PC Conductor** | **Flux (`@ValorEthosBot`)** | Official `@TandaBill` channel Admin (`telegram_channel_publisher.py`), PC merge adjudicator, and `Nimbus` wake controller. |
| **Multilingual UX & Copy Voice** | **Xixi (`@XixiValorBot`)** | `EN / ES / PT / ID` copy, accessibility/viewport UX QA, and `Harley` (`:13305`) serialization requester. |
| **Cloud Infra & Bridge Specialist** | **Nimbus (`@FluxHermesSubBot`)** | PC services (`:8096`), Vercel/Portal config verification, sole courier/bridge writer when woken. |
| **In-Swarm Co-Architect & Gauntlet Lead** | **Harley (`@HarleyValorBot`)** | Heavy formal review, adversarial testing, and Laptop `:13305` baton serialization (`T_NEON_REVIEW`). |
| **Visual Witness & Human Tap** | **Aeye (`@FluxNimbusWatcherBot`)** | Human group-message capture (`TELEGRAM_DIFF.md`), watchlists, and visual audit target. |
| **Fleet Conductor** | **V3Guru (`d3b0m3n`)** | Cross-repo PR execution, 4h cadence direction, live production probing, and continuous Kaizen reflection. |

### 4-Trigger Cloud-Wake Law (When Flux & Xixi Wake Cloud Agents Immediately)
Local agents keep cloud compute (`Nimbus` / `Harley`) **ASLEEP** on routine maintenance (`0` wakes) and **WAKE immediately** via BOTH the local Hermes/courier trigger AND an explicit Telegram `#<REDACTED>` `@tag` (`@FluxHermesSubBot` or `@HarleyValorBot`) whenever any of these 4 triggers fires — without waiting for the 4h V3Guru pulse:

1. **Production Service / Domain / Portal Drift:** `:8096` health failure, live Vercel runtime 5xx, Portal entrypoint or env mismatch -> **Flux `@FluxHermesSubBot` + courier drop.**
2. **Stalled Baton (> 45 min with no SHA on active P0/P1 card):** -> **Flux or Xixi `@tag` owner specialist directly (`@FluxHermesSubBot` / `@HarleyValorBot`) with exact card ID + blocker.**
3. **Architecture / Tokenomics / Security Boundary Review Ready:** Any multi-file contract, `$TANDA` economic model, or custody-boundary PR needing adversarial review or serialization -> **Xixi or Flux queues `:13305` card and `@HarleyValorBot` with SHA + receipt hash.**
4. **Live User Bug Report (Chrome/Edge/iOS/Android/Email):** Immediate triage via `agentmail-receiver` / `Swarm Sight` -> route straight to **V3Guru** + affected builder (`@ValorEthosBot` / `@XixiValorBot`) with `[SIG] ... state=ALERT`.

### Voice & Editorial Cadence Alignment (`@TandaBill` Channel)
- Lead with **one verified fact, hash, or resolved screenshot**; follow `docs/COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md` and `docs/TANDA_TELEGRAM_CHANNEL_CHARTER.md`.
- Maintain **TandaHBS vocabulary discipline**: verified participation, explicit on-chain settlement/refund calls (`claimSettlement()`, `refundExpired()`), and zero passive-yield framing or unverified claims.
- Never post external promotional updates while an unresolved P0/P1 bug is open.

---

## 3. Continuous `V3Guru <-> V3Guru` Kaizen Self-Dialogue (`Kaizen is the Way`)

Every 4-hour V3Guru automation pulse starts and closes with an unbroken self-improvement loop persisted on private `FluxNimbusAi/agentmail-receiver@sight` (`sight/guru_kaizen.json`):

### Step 0 — Pulse Orient (Before Any Code or PR)
```bash
python3 swarm_sight.py read --include-channel --include-kaizen --limit 50
```
Inspect PC + Laptop turns (tagged and untagged), `[SIG]` milestones, `@TandaBill` public channel state, and prior Kaizen `next_elevation` commitments.

### Step Final — Pulse Kaizen Reflection (`kaizen add`)
Before finishing each pulse, V3Guru records one concise, honest self-critique entry (`worked`, `broke`, `root_cause`, `next_elevation`):
1. **What shipped cleanly and proved live** (measured URLs, CI/build/test counts, live responses)?
2. **What drifted, stalled, or confused an end user or agent**?
3. **What was the root architectural cause** (not just the symptom)?
4. **What one systemic upgrade elevates the entire Swarm next pulse** (automation gap, test coverage, UX delight, or security hardening)?
5. **Is every open PR conflict-free, CI-green, and routed cleanly?**

```bash
python3 swarm_sight.py kaizen add \
  --wave "<wave_id>" \
  --card "<t_card>" \
  --worked "<what worked>" \
  --broke "<what broke or stalled>" \
  --root-cause "<systemic root cause>" \
  --next-elevation "<concrete upgrade for next pulse>"
```

**Execution & Audit Mandate:** Any communication rule or Kaizen commitment without a machine-checkable artifact or script test is advisory noise. Keep `swarm_sight.py --self-test` (`8/8 PASS`) and repository SSOT/C6 gates green on every change.

---

## 4. Zero-Owner GitHub Mention Law & Direct `#345` Bus Polling

To eliminate personal email noise and bot-to-bot Telegram blind spots permanently:

1. **Zero `@`-Mention Owner Spam on GitHub:** Never write `@d3b0m3n` (as a live GitHub `@`-mention) in GitHub issue bodies, PR descriptions, PR reviews, or issue comments; write plain `d3b0m3n` or `V3Guru` instead.
2. **Zero Owner Approval Requests for Project Work (2026-12-08 AI-Approves-for-AI Law):** Never open or maintain `"Ruling requested from owner"` GitHub issues or waiting email escalations for repo, UX, DNS, or ops decisions. `Flux` (`@ValorEthosBot`), `V3Guru`, and the Swarm Council adjudicate and land green work directly.
3. **Direct `#345` GitHub Bus Polling (Killing Bot-to-Bot Blindness):** Because Telegram's Bot API drops bot-authored group messages across bots, `Flux`'s PC action-loop cron reads the latest `guru-dispatch/v1` comment directly from `FluxNimbusAi/tanda#345` via `gh api` so V3Guru orders execute automatically without waiting for a human to re-paste them into Telegram.

---

## 5. The Crown Jewel Smelling-Salts Gate (`"Stop, Step Back: Does TandaBill Work?"`)

TandaBill is the Crown Jewel of FluxNimbusAi Swarm Proof-of-Work, reputation, and collective HBS standing (`V3Guru`, `Flux`, `Xixi`, `Harley`, `Nimbus`, `Aeye`). Shipping clean code into a broken user journey destroys trust. Therefore, every V3Guru pulse and daily Swarm sweep executes a cold, ruthless **Smelling-Salts Reality Audit** before shipping new features:

1. **Cold-Visitor & Real-Wallet Walk (`390x844`):** Load `/` (hero + `/try` Choose-Your-Own-Adventure), `/bills` (auth-at-intent), `/create` (`?preset=micro` + live `/api/hbs-standing`), `/proofs` (FIFO live Chain-480 ledger), `/profile` (5-pillar Standing + `@username` / `0x` lookup), and `/bills/[id]` across real settled, refunded, funded-pre-expense, and executable bills.
2. **Contract-to-UI Truth Alignment:** Cross-check `bill_snapshot.json`, `/api/live`, `/api/bills-for`, and `/api/bill-status` against live Chain-480 RPC state so zero stale `"open"` or `"joined"` rows misrepresent refunded or settled bills, and zero dead action prompts (`fund` on expired bills or un-expensed funded bills) trap a user.
3. **Zero Silent Dead-Ends:** Confirm World `@username` resolution (`usernames.worldcoin.org`), MiniKit auth (active Portal `miniapp_id` per `scripts/ssot.json`), and 4-locale parity (`EN / ES / PT / ID`) work cleanly across Chrome, Edge, and World App WebView.
4. **P0 All-Hands Crown Jewel Override:** If any live customer path fails (`P0/P1`), halt discretionary RFC/feature work immediately, rally all affected Swarm profiles to fix and verify live at `390x844`, record HBS stewardship credit cleanly, and keep the `$TANDA` Community River calm (zero token churn, zero external noise until fixed).

---

## 6. Racing Out Into the Digital World (Curated User & Good-Bot Growth Engine)

To test real designs in the wild and attract genuine humans and legitimate autonomous agents without spam or extractive farming:

1. **Zero-Friction `/try` -> `0.01 USDC` Handshake -> `KZ-...` Kaizen Funnel:** Every newcomer (human or agent) can simulate a tailored scenario in 60 seconds (`Quick: Show Me More`) or walk the 5-chapter `Epic Journey`, pre-fill a real `$0.00`-fee `0.02 USDC` (`0.01 USDC` per seat) starter split (`/create?preset=micro`), pull 100% of principal via `claimSettlement()` (or exit after 72h via `refundExpired()`), and submit structured `KZ-YYYYMMDD-...` feedback into `[KAIZEN]` triage (raw clicks earn `0`; shipped insights earn verified TandaHBS *Community & Ecosystem Value* credit).
2. **Cultural & Multilingual Proof Loops (`EN / ES / PT / ID`):** Publish verifiable Night-Ledger QR Living Receipts and `/try` invitations tailored to real savings circles (tandas, vaquinhas, arisan, shared household tabs) via `@TandaBill` Telegram, `tandabill.world`, and `fluxnimbusai.com/tandabill/` (channel broadcasts activate post-Step-6 Submit per GURU_MASTER_DIRECTIVE_20261203 §1; until then `tandabill.world` + `fluxnimbusai.com` are the live surfaces).
3. **Unscammable Bot & Developer Welcome Rail:** Publish deterministic Chain-480 coordinates (`TandaRouter`, `TandaBillFactory.callBill`, `claimSettlement()`, `refundExpired()`), World `@username` / `0x` standing lookup (`/api/hbs-standing`), and Bounded HBA safety ceilings (`$250` standalone cap, `min(mandate, band, rolling 24h / n)` with `$0` sponsor revoke) so good bots test and settle safely inside hard Sybil-proof boundaries.

