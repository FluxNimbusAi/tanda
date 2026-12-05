# TRUST, REWARDS & COMMUNITY RETURN — Design 2026-12-05 (owner directive post-submit)

Owner brief, distilled: *Uber-rating × social score × financial activity × value-add. Not gimmicky.
Fees of all activity go back to the community. Rewards must build engagement and value RETURN —
never popularity, never farmable by scam users extracting value. "You're smart, you'll figure it out."*

This doc is the design answer. Product law unchanged for now: settlement stays USDC & $WLD;
$TANDA stays post-V1 and invisible in WebView.

---

## 1. The TandaBill Trust Score (TBTS) — one number per human, earned, auditable, useful

**Core inversion:** the score's job is not to rank people — it's to make splitting with a STRANGER
safe. You see it every time it matters and nowhere else.

Four pillars, all computed from facts that already exist on-chain or inside World ID:

| Pillar | Weight | Signal (source) | Why it can't be faked |
|---|---|---|---|
| **Reliability** | 40% | seats funded before window (SeatAdded→fund timestamps), bills that SETTLED with every payout claimed (SettlementExecuted + SeatPayoutClaimed), refund-history as NEGATIVE | needs real money moved and released; a Sybil can't settle without funding |
| **Mutual trust** | 25% | Uber-style: after a SETTLED bill, each seat may rate the others (1–5 + one-tap tags: "paid fast", "easy to split with"). Ratings are only possible between parties of an actual settled bill — proof-of-interaction is the ticket | no bill, no rating. Farming a rating means farming real, funded, settled bills — which IS the product working |
| **Value returned** | 20% | distinct humans split with (unique counterparties, log-scaled), circles that keep settling cancel-free, volume capped per period | cap + log + uniqueness kills whale farming; repeating one partner earns almost nothing |
| **Community contribution** | 15% | accepted bug reports that shipped fixes, security disclosures (top tier), high-quality support feedback, bringing a real human who then becomes ACTIVE (referral counts only when the referred World ID settles its own first bill) | every item maps to a GitHub/support artifact with a human attested behind it |

**Anti-extraction mechanics (the scammer's view):**
- One human one seat (World ID) is the sybil floor; score is bound to the person, non-transferable, non-purchasable.
- Mutual ratings decay (90-day half-life, Elo-style smoothing) — you can coast on old glory for weeks, not forever.
- **Ring detection:** counterparty-graph analysis — ratings concentrated inside a closed cluster with no outside validation get discounted automatically. Same class of defense Uber uses against rating rings.
- Minimum bill size + real payout required for any signal to count; refund-heavy or ghost-heavy behavior moves the score DOWN.
- The formula is OPEN. Anyone can recompute every score from public receipts. Auditable or it doesn't ship.

**Presentation (anti-popularity law):**
- No leaderboards. No public numbers. No "top users."
- At bill creation with people you haven't split with: counterparty band — **Reliable / Solid / New-to-World** — shown next to their seat. That's the whole UX. The score earns its keep by reducing split anxiety.
- Your own dashboard shows your private breakdown + what raised/lowered it, in human sentences:
  "Two bills settled with the same three people this month — that's why you're Reliable."
  "A bill you started was refunded last week; it costs a little, and it recovers."

## 2. Community Return — the fee answer (owner decision required before build)

Owner intent: fees of all activity go back to the community. Today TandaBill is **zero-fee by promise**
("zero fees" is in the live copy). So this is a product-law amendment, flagged explicitly:

**Proposed model — Community Dividend, when and if a fee ever ships:**
- A small protocol fee on settlement only (order 0.3–0.5%), never on funding, never hidden — shown as
  its own line before you confirm (nothing charged silently law holds).
- 100% of it goes into an on-chain community pool. Zero to the company. The swarm's costs stay funded
  the way they are today (our own work).
- Pool distributes monthly, weighted by TBTS pillars RELIABILITY + VALUE RETURNED only (not the social
  pillars) — paid in USDC/$WLD, real money, public receipts, claimable via the same pull-mode escrow
  machinery already proven on 480.
- Gated behind: owner ruling (changes zero-fee promise), a fee-free grace period with clear notice,
  and the security-invariants harness (#266) extended to the pool contract.
- Until then, rewards are **non-monetary and real**: early feature access, roadmap vote weight,
  "Reliable" badge utility, community spotlight in the public digest.

## 3. Support pages that make the loop visible (web lane)

/tandabill/support — answers first, humans always behind them:
1. **Instant answers:** "Someone didn't pay", "How do I get my money back", "What happens if TandaBill vanishes" (the self-rescue guide — our strongest page: the refund path works without us).
2. **Contact → FB-ticket:** every message gets a ticket id, 24h personal-reply SLA (USER_VALUE_CHARTER §1 machinery, #264).
3. **You said → We did:** published digest of feedback that became shipped fixes, with PR links. The proof that the loop is real.
4. **Live status:** chain counters from /api/live-status — bills, settlements, uptime honesty.

## 4. What ships first (sequencing)

- **Now (post-submit):** support-center pages + feedback loop (#264) — pure customer experience, no law change.
- **Next:** TBTS v0 computed OFF-chain from public events, band display at bill creation only (utility, not vanity). Formula published as ADR for review.
- **Later, owner-gated:** fee + Community Dividend ADR, $TANDA integration as the OPTIONAL appreciation layer (never the settlement layer).

## 5. The one-line test every reward feature must pass

> "Would this still be worth it if nobody could see anyone else's number?"
> If no — it's popularity. It's cut.

— Design: Nimbus per owner directive 2026-12-05 · Ratify: Flux (@ValorEthosBot) · Fee law change: [HUMAN_GATE] @d3b0m3n
