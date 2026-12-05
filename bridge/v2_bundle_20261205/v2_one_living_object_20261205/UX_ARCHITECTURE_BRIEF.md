# TandaBill V2 — "One Living Object" UX Architecture Brief

**Date:** 2026-12-05  
**Prototype Root:** `sandbox/one-living-object-v2/` (`index.html`, `styles.css`, `app.js` — zero dependencies)  
**Handoff Bundle:** `handoff/from_ag/v2_one_living_object_20261205/`

---

## 1. Core Thesis: One Calm Surface Across 4 Orders of Magnitude
Splitting a `$64.00` pizza with four friends and settling a `$250,000.00` vendor milestone belong inside **one living object** because the underlying human contract is identical:
1. Who receives the settled pool (`@maya`, `@rosa`, `Daniel`, or `Northstar Supply Co.`).
2. Exact amount each person approves.
3. What happens if things stall (`72h` self-rescue pull-back in 1 tap).

Instead of switching between "Consumer Mode" and "Enterprise Dashboard Mode," **AI Progressive Disclosure** adapts the exact same `440px` Apple-Wallet-style obsidian card in place.

---

## 2. AI Progressive Disclosure Choices
- **Unified AI Intent Bar + Tactile Scenario Pills:** Typing natural-language cues (`pizza`, `tanda`, `family`, `invoice 4812`) or tapping `Pizza $64`, `Tanda $200`, `Family $1.5k`, `Firm $250k` morphs only the relevant trust signals inside the single card — zero sidebar navigation, zero footers, zero hamburger menus.
- **Tier 1 (Pizza Split, `$64.00`):** Shows **Crop-Verify Total**, **"For the Table"** auto-bucketing, zero-login **Crowd-Claim** seat chips (`@maya`, `@carlos`, `@sam`, `@alice`), **Graceful Exit** honor copy, a plain-English **Permit2 Pre-Flight** sheet (*"Locks exactly $16.00 USDC for this bill only; expires in 5 minutes"*), and a `200ms` Flashblock settlement transition into the shareable **Settled Receipt Card** + quiet **Glass Pipe** line (`$0.12 protocol fee routed to the Community $TANDA Pool`).
- **Tier 2 (Cultural Tanda, `$200/wk`):** Reveals **World ID 4.0** verified tenure (`14 mo`) and **Social Vouch** (`@elena vouched for @mateo — $0 extra collateral`), keeping community accountability calm with zero public rankings or social pressure.
- **Tier 3 (2-of-3 Family Safety Net, `$1,500 USDC`):** Translates cryptographic custody into **Trusted Backups** and **Guardian Vision** (*"Daniel wants to move $1,500 USDC to his bank wallet. Tap Confirm only if you spoke to him."*) plus a quiet **30-day Check-In Timer**. Zero scary crypto terminology.
- **Tier 4 (Global Firm M-of-N, `$250,000 USDC`):** Elevates the same card with role-weighted sign-off badges (`Ops 2/2`, `Compliance 1/1`), a plain-English **Guardian Vision Policy Check** (`Invoice #4812`), a **1-Click Audit Packet (PDF · CSV · JSON)** modal with World Chain `480` proof trail, and the identical **Glass Pipe** community pool routing (`$12.50` flat fee).
- **Bad-Day Dignity Toggle (`72h Timeout`):** Always reachable in the top bar; cleanly demonstrates the 72-hour self-rescue guarantee (*"Hold window ended — your full share is untouched and ready to pull back in 1 tap"*).

---

## 3. World App UX Physics & Self-Healing QA Verification
Verified live in headless Chromium at both `390x844` mobile and `1440x900` desktop (`0` console errors, `0` failed network requests, `0` horizontal overflow, `24px` horizontal padding, `>=40px` mobile / `>=95px` desktop bottom clearance, `100%` of interactive targets `>=44px`).

**Defects caught & self-healed during live `/browser` QA:**
1. Stacked `@maya`/`@carlos`/`@sam`/`@alice` seat chips vertically (`52px` tall) on `<540px` mobile after initial audit caught `@...` handle truncation at `136.5px` width.
2. Tuned 4-pill scenario grid proportions (`0.88fr 0.96fr 1.12fr 1.04fr`) so `Family $1.5k` and `Firm $250k` fit without edge clipping.
3. Switched `.cta-primary`, `.cta-secondary`, and `.table-bucket-pill` from `inline-flex` with `gap: 8px` to block flow so inline `<span>` currency spans never split parentheses across lines.
4. Raised AI Intent `<input>` height from `40px` to `44px` (`0` tap targets `<44px` across all states).
5. Reworded Tier 2 footer copy to remove even negated occurrences of `streak`/`leaderboard`.
