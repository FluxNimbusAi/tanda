# TANDABILL — UX, USER TRUST & PRODUCT EXCELLENCE BRIEF

**Date:** 2026-12-03  **From:** Owner (@d3b0m3n) + Guru (Gemini)  **To:** Flux (@ValorEthosBot) & Nimbus (@FluxHermesSubBot)
**Scope:** FluxNimbusAi/tanda-miniapp (Home, /create, /bills, /guide, /explorer, /profile) + FluxNimbusAi/fluxnimbusai-web (fluxnimbusai.com/tandabill/faq)
**Purpose:** Elevate TandaBill from a technically verified Mainnet 480 escrow protocol into a world-class, unmistakably trustworthy consumer Mini App that first-time World App users understand in 5 seconds and trust with real USDC and $WLD.

## 0. How to Use This Document (Guardrails vs. Creative Freedom)

Engineering is proven (TandaBillV2, TandaBillFactory, TandaRouter live + bytecode-verified on 480; bundle-clean build). The new bar: **"would a cautious, real-world user actually put their hard-earned money into this app on their first visit?"**

- **Locked (Hard Invariants):** live bugs that must be eliminated; World App Store Review compliance (docs.world.org/mini-apps/guidelines/app-guidelines & /policy); non-negotiable user-trust facts; standing law that **agents execute all technical work end-to-end** (zero copy-paste chores to owner).
- **Full creative freedom:** visual polish, motion/micro-interactions, iconography, card hierarchy, spacing rhythm, component composition, engineering patterns. This is a standard of craft, not a pixel spec.

## 1. Critical Live-Device Catches (fix before Store submission)

Fresh phone walkthrough 2026-12-03 20:01–20:07 EST, post Mainnet-480 cutover, surfaced four defects that hurt trust and will trigger World review pushback:

1. **P0 — Two different homepages colliding.** On one load/return path Home renders a header + stacked "Sign in to see your bills" pill AND the broken, vertically clipped "Connect wallet | World Test" capsule. On another load Home renders the clean TandaBill header with zero auth clutter.
   **Hard fix:** diagnose the two surfaces / stale return routes (/ vs /home, /guide back-link, hydration/auth-state branching) and collapse into **ONE canonical Home component**. The clipped capsule must never appear anywhere again.
2. **P0 — /guide still ships live Sepolia testnet copy** ("Held by the TandaBill contract on World Chain Sepolia"; "No — it runs on the World Chain Sepolia test network with test USDC…") and strips the 5-tab nav in favor of a "← Back to TandaBill" header.
   **Hard fix:** eliminate all stale Sepolia copy on /guide. Fold the consumer walkthrough onto the Home scroll-down (§3) and either redirect /guide → /#how-it-works or keep /guide 100% synced inside the 5-tab shell on Mainnet 480. Zero Sepolia HTML anywhere.
3. **P1 — Mainnet integrity of "Sample bill" & "Latest settled".** Home shows "Latest settled · $0.02 USDC · Paid out ✓ →". Verify it is not pointing at a Sepolia 4801 bill (0xdc44845b…) or stale cache. On Mainnet 480 every clickable example/receipt/Explorer link must point strictly to real 480 state — or show a clean, honest Mainnet empty/preview state until the first real 480 micro-bill settles.
4. **P1 — Mobile browser vs World App WebView hygiene.** Inside WebView (MiniKit.isInstalled() === true) keep the global footer bar hidden (World "avoid footers" rule) and studio credit cleanly on /profile only. On standard browsers never stack two "brought to life by FluxNimbusAi.com" lines on /profile.

## 2. Think Like the User

Two personas open TandaBill inside World App:

- **Everyday World App user:** mobile-first, often international (LATAM, SEA, EU, US), holds $WLD/USDC in-app, expects consumer simplicity, <2–3s load / <1s nav, does not care about contract architecture — only about not getting burned.
- **Crypto-savvy user:** has seen drainers, infinite approvals, rug pulls, stuck contracts. Will not sign real money unless the app proves non-custodial safety, exact-amount permissions, verifiable exit hatch.

**Lead them to water** — describe the exact anxious moment, not internals:

1. **Group splits & shared costs** (tandas, dinners, trips, tickets, shared rent): one person fronts, others forget, group-chat debt chasing. TandaBill: everyone locks their share up front in USDC or $WLD; funds move only when the group confirms.
2. **1-on-1 P2P deals with someone you don't fully trust** (freelance gigs, event tickets, online trades, local services): transfers are irreversible; whoever goes first absorbs 100% scam risk. TandaBill: buyer locks payment into a neutral World Chain contract; seller sees verified funds; auto-release when both confirm.

**The five silent fears before the first "Fund" tap** (UI answers high-level; Technical FAQ answers deep):

1. *"Can TandaBill drain the rest of my wallet?"* — Never. You sign a short-lived Permit2 approval for the **exact bill amount only** (5-minute expiry; unlimited approvals rejected at contract level).
2. *"What if the other person ghosts me?"* — If a settlement isn't confirmed within **72 hours** you pull 100% of your deposited funds back.
3. *"What if the website goes offline?"* — Your bill lives in its own isolated contract on World Chain (480). Even without our site or router you can call `refundExpired()` directly on-chain after 72 hours.
4. *"Gas fees or network switches?"* — Inside World App, standard World Chain transactions are handled natively from your wallet.
5. *"Is this real money? Hidden fees?"* — Yes: real USDC or $WLD on World Chain Mainnet, zero platform custody, zero hidden checkout spread.

## 3. Redesign Blueprint: One Iconic Home + Scroll-Down "How It Works"

Replace the D-grade /guide with a **two-tier Home** — clean at first glance, rewarding when scrolled.

### Viewport 1 — above the fold (clean & iconic)

- **Single canonical header:** TandaBill shield + title, consistent across every visit; never a broken/clipped Connect-wallet variant.
- **Focused hero card:** crisp value prop (keep "Split the tab without the awkward" energy or refine to cover group splits + trusted P2P). **One primary CTA:** Create a bill (signed-out taps prompt clean sign-in at moment of intent — no stacked wallet bars in the hero). **One secondary CTA:** See a live bill (strictly Mainnet 480 proof). Remove the "How it works" button from inside the hero card so it breathes.
- **Live proof strip:** Latest settled · … · Paid out ✓ → — strictly Mainnet 480 data.
- **Scroll cue:** subtle "How it works ↓" anchored at the bottom of viewport 1, above the persistent 5-tab bar.

### Viewport 2 — below the fold (#how-it-works, tight/visual/high-trust)

World flags excessive scrolling and heavy footers: keep this **~1.5–2 mobile viewports total, zero fluff, overscroll-behavior: none, anchored above the 5-tab bar.** Craft: icons, electric-blue/pink accents, crisp typography, scannable cards.

1. **"Built for real life"** — 2–3 relatable use-case cards (group trips & dinners; shared tickets or rent; freelance & P2P trades), problem solved in 1 line each.
2. **"How escrow protects everyone"** — visual 3-step timeline:
   1. **Set the split** — pick people by @username, choose USDC or $WLD, set amount. No money moves yet.
   2. **Lock funds in escrow** — everyone funds their exact share into a neutral World Chain contract — never a stranger's wallet or ours.
   3. **Confirm & release** — when everyone confirms the contract pays out automatically. Ghosted? Pull 100% back after 72 hours.
3. **"Why your wallet stays safe"** — 4 compact trust badges: **Zero custody** · **Exact-amount approvals** (5-min Permit2 cap; unlimited blocked) · **Real humans** (World ID verified seats) · **72h automatic exit** (self-service refund, even direct on-chain).
4. **Bottom action pair:** Primary **Create your first bill** → /create. Secondary **Security & Technical FAQ ↗** → https://fluxnimbusai.com/tandabill/faq (already allowlisted on Portal Additional Domains).

Creative options: expandable accordions, horizontal swipe chips, mini state diagram Created → Funded → Confirmed → Paid / 72h Refund. "A $50M fintech product, not a hackathon readme."

## 4. The Trust Anchor: Technical & Security FAQ

Dedicated, crisp, customer-facing FAQ on FluxNimbusAi/fluxnimbusai-web:

- **Canonical URL:** https://fluxnimbusai.com/tandabill/faq — with clean redirects from /TandaBill/FAQs, /tandabill/faqs, /tandabill/faq/ (mixed-case/plural never 404).
- **Homepage cleanup:** TandaBill card copy "USDC escrow" → "USDC & WLD escrow"; add "Read the Security FAQ →" directly under "Open TandaBill →".

**Required sections (plain English first, proof one click away):**

1. **How TandaBill works under the hood (non-custodial architecture).** Wallet → TandaRouter (stateless entrypoint) → isolated per-bill escrow contract (TandaBillV2 clone). Each bill = its own dedicated immutable escrow contract. Neither TandaBill nor FluxNimbusAi can move, seize, or redirect funds in an active bill.
2. **Verified World Chain Mainnet (480) contracts** with live Worldscan 480 links (trigger source verification so Solidity is inspectable):
   - TandaRouter `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6`
   - TandaBillFactory `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691`
   - TandaBillV2 (impl) `0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a`
   - Canonical Permit2 `0x000000000022D473030F116dDEE9F6B43aC78BA3`
   - Tokens: USDC `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` · WLD `0x2cFc85d8E48F8EAB294be644d9E25C3030863003`
3. **Wallet permissions & Permit2 protection.** The approval authorizes Uniswap Permit2 AllowanceTransfer bound to the **exact deposit amount** (approved == pulled == credited), **5-minute (300s) max TTL**, contract-level **rejection of unlimited (uint160.max) approvals**. Router holds **zero custody** between transactions; tokens move atomically wallet → bill escrow.
4. **What if someone ghosts — or TandaBill goes offline?** 1-hour settlement confirmation window; 72-hour MAX_HOLD; **Deposit-Only Emergency Pause (A10):** even if the guardian pauses new activity, confirmations/payouts/refunds can NEVER be paused; **direct on-chain self-rescue:** after 72h any funder can call `refundExpired()` on the bill's own contract address — no website or router required. (World Smart Contract Guidelines: zero owner withdrawal/seizure.)
5. **USDC vs $WLD, exact refunds & fees.** USDC for price-stable dollar splits; $WLD is the native token — state clearly that $WLD market price can fluctuate while locked. Refunds always return the exact deposited token amount (even on partial claims or odd decimal splits). Zero hidden TandaBill checkout markup; World App handles standard World Chain transaction sponsorship inside the app.
6. **World ID & privacy.** Zero-knowledge proof of personhood: each seat is a verified real human without TandaBill ever seeing iris scans, biometrics, or government IDs.
7. **Practical troubleshooting & edge cases.** "Created a bill by mistake before funding", "One person in my group didn't confirm", "Verify my receipt independently on Worldscan", "How to reach support / report an issue".

## 5. Anti-AI-Slop Copy Standards & Vocabulary Cleanup

- Write like a calm, sharp human product designer — not a contract spec, not an LLM.
- **Kill em-dash walls:** max one em-dash per screen.
- **One helper line per control** — never explain the same disabled button twice.
- **Unified vocabulary:** People / Circle / Friend (not "Counterparty"/"payee"); Your share / Amount (not "escrowing"); Confirm & release (not "Say the deal was kept, from your side"). Never expose internal code words (TandaRouter, selector, "Not available in this bill state", "≤ cached", "mainnet lane").

**Before → after table:**

| Screen & element | Current (needs fix) | Crisp human standard |
|---|---|---|
| /create top intro | "The contract holds the escrow — a settlement nobody confirms refunds you in full after 72 hours." | "Funds stay locked in a neutral contract until everyone confirms, or refund in full after 72 hours." |
| /create recipient label | "Counterparty — World username or wallet" | "Who are you splitting with?" (placeholder: @username or 0x…) |
| /create amount subtext | "USDC on World Chain — up to 6 decimals. The bill is created empty; you fund this amount in the next step." | "Step 1 creates the bill (no money moves yet). Step 2 locks your USDC in escrow." + when $WLD: "WLD price can change while held in escrow." |
| /create submit area | top sentence + "Create bill — then fund it" + below-connect helper | delete top sentence; button "Create bill" (or muted "Sign in to create bill"); ONE helper: "Add at least one person and an amount to continue." |
| Bill action cards | "Say the deal was kept, from your side." / "Not available in this bill state." | "Confirm everything is complete on your end." / settled-refunded: HIDE unavailable write buttons (no dead developer boxes) |
| Explorer | "counts render live from the same selector" / "≤ cached 03:36 AM" | "Verified World Chain receipts." + clean relative time ("Updated 2m ago"/"Live on World Chain"); header counts == displayed ledger |

## 6. Designer-Eye Polish (creative sandbox)

- **Always show humans, not hex:** resolve @username via MiniKit.getUserByAddress() everywhere a participant appears; truncated 0x… only as fallback.
- **Loading & transaction feedback:** <2–3s initial / <1s actions; concrete step progress ("Confirming on World Chain…" → "Locked in escrow ✓"), not generic spinners.
- **Smart empty states** on /bills (signed-in, none yet) and /explorer (no 480 settled bills yet) — welcoming and actionable, not broken.
- **Safe-area & scroll discipline:** overscroll-behavior: none; 24px keyboard clearance on /create; centered toasts below TopBar; zero horizontal jitter 360–430px.
- **Post-submission horizon (don't block launch):** EN/ES/PT localization for LATAM "tandas" growth.

## 7. Sequencing & Execution Discipline

1. Finish active verification first (L1 Anvil-480 replay ✅ 8/8, L3 visual/QR, Flux independent audit ✅ BUNDLE-CLEAN 101e6f3af).
2. **PR A (tanda-miniapp):** one canonical Home + tight #how-it-works scroll + /guide fix-or-redirect + Sample bill/Latest settled strictly 480 + §5 copy polish across /create,/bills,/explorer,/profile. Verify zero testnet strings in **served JS chunks AND rendered DOM** (390×844 Web + simulated WebView screenshots).
3. **PR B (fluxnimbusai-web):** ship /tandabill/faq (all 7 sections, live Worldscan 480 links) + mixed-case redirects + homepage card "USDC & WLD escrow" + FAQ link. Verify HTTP 200 live.
4. **Final Portal cutover (Track C):** on owner's "Withdrawn", configure_mini_app (480 entrypoints, Permit2 [USDC,WLD], domains incl. fluxnimbusai.com, empty payment addresses, 2/day notifications, <25-word human description) + text-free Content Card + crisp 390×844 screenshots of the NEW Track A UI + full get_app_config readback. **submit_app_for_review HELD** until owner phone smoke ($0.10 USDC + 0.1 WLD) + SUBMIT GO.

> Take ownership of the craft — make it look, read, and feel like an app you'd trust with your own money on day one.
