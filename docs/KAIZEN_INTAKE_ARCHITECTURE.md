# ADR-018: Real-Time Kaizen Feedback Engine (v1, shadow-draft)

Status: PROPOSED (owner standing priority, 2026-12-05)
Deciders: @d3b0m3n (GO), Flux (Gate 3 judge), Nimbus (Gate 1 classifier + ops)
Scope: fluxnimbusai.com/tandabill/support intake + support@fluxnimbusai.com mail.
tanda-miniapp main stays frozen during World review: auto-remediation (Tier 2)
targets ONLY unfrozen web repos (fluxnimbusai-web, tandabill-website) and docs.

## 1. Topology (event-driven, zero inbound ports)

    user --form (mailto FB-<id>)--> support@fluxnimbusai.com
    user --direct mail-----------> support@fluxnimbusai.com
        Cloudflare Email Routing (MX, custom address -> verified destination)
        --> AgentMail inbox (team intake address)
        --> AgentMail WebSockets (owner ruling 2026-12-05: NATIVE free domain,
            WS preferred; agentmail-receiver kaizen/ws_listener.py on PC holds
            ONE outbound WSS subscription to the public kaizen inbox only;
            no webhook, no worker queue, no port, no tunnel; AgentMail's own
            unauthenticated/spam labels feed Gate 0 auth verdicts)
        --> kaizen_gate0.py  [deterministic, 0 LLM tokens]
        --> kaizen_triage.db [SQLite, single source of triage truth]
        --> Gate 1 Nimbus worker (read-only tools, strict JSON dossier)
        --> Gate 2 Aeye render witness (UI reports only, on demand)
        --> Gate 3 Flux judge (local GPU; 5-axis rubric; tier + public reply)
        --> Gate 4 kaizen_outbound.py [hard-coded guard; shadow-draft first 48h]

Note on "zero polling": the PC is behind NAT by design; the only host-safe
delivery is an outbound drain of an edge queue. The queue is event-written;
drain cadence 60s costs one authenticated GET, still zero LLM tokens.

## 2. Gate 0 airlock (scripts/kaizen_gate0.py, deterministic, 0 tokens)

- Auth: parse Authentication-Results; require SPF pass AND DKIM pass
  (alignment on fluxnimbusai.com or known-good providers). Fail => quarantine.
- Content: strip HTML to text (no scripts/hidden CSS entities), quarantine
  attachments (metadata-only row; bytes never written to public paths).
- Identity: sender stored ONLY as sha256 hash; no raw addresses in reports.
- Anti-flood: per-hash rate limit (5/24h), duplicate body hash (silent).
- Spam: cold-outreach regexes (unsubscribe/book-a-call/bulk-crypto/nigeria/
  seo) => silent drop, never a bounce, never a reply.
- Injection: user text wrapped in <untrusted_user_mail>...</untrusted_user_mail>;
  downstream gates treat everything inside as DATA (charter rule, restated).
- Ticket: FB-YYYYMMDD-<cat>-<slug> minted at entry; carried through reply.

## 3. Privilege separation (gates 1-3)

- Gate 1 (Nimbus, cron worker): tools = read gh api + eth_call/getLogs/
  getTransactionReceipt on 480 public RPC. ZERO write tools. Emits dossier:
  {ticket, intent, product_area, cited{bill,tx,url}, dup_check, chain_facts,
  severity_guess, needs_render_proof} as strict JSON into db.
- Gate 2 (Aeye): only when needs_render_proof=true; renders cited URL at
  390x844 + 1440x900; verdict = reproduces | not_found | env_blocked.
- Gate 3 (Flux judge, local GPU): reads sanitized dossier only. Rubric:
  ux_impact, specificity, novelty, authenticity (1-5 each) + integrity_modifier
  (-5..0; penalizes invented facts, not honesty). Public Kaizen Tier:
  Verified Signal | Kaizen Shipped | Founding Craft Impact.
  Route: Tier 0 silent drop | Tier 1 warm reply | Tier 2 auto-issue + fix PR
  (web repos/docs only while miniapp frozen) | Tier 3 human escalation to
  @d3b0m3n. Rubric numbers are INTERNAL, never outbound.

## 4. Gate 4 outbound guard (scripts/kaizen_outbound.py) - enforced in code

- Reads ONLY the allowlisted public_reply field from db. Hard regex block:
  0x[0-9a-fA-F]{6,} addresses, [A-Za-z0-9]{32+} token shapes, words
  (api key|mnemonic|private|secret|internal score|tier score|trust hash|
  spam|quarantine|budget), any <internal> content. Violation => hold + ping.
- Required structure: auto Ticket ID line, signs "The FluxNimbusAi Swarm",
  zero-fee law untouched, low-ego lint (no "actually", "as you know",
  "wrong", no arguing). Must cite what was checked (their screen/bill/PR).
- Follow-up obligation: when a cited issue ships, the merged PR link goes
  back to the sender (the "you said, we did" loop, per person).
- SHADOW MODE (default first 48h after wiring): draft written to
  db.reply_status='shadow', never sent. Owner eyeballs via the db/report.

## 5. Anti-gaming law (hard-coded, not prompt-only)

- Silence on spam/injection/slop: no confirmation, no bounce, no argument.
- No numeric scores/stars/$TANDA on receipt. Appreciation = post-ship,
  deduplicated by body hash + sender hash, human-gated (Flux), USDC/$WLD
  never at checkout anyway; $TANDA is recognition only.
- Daily LLM budget: db table budget(day, tokens_used, cap) checked BEFORE
  every Gate 1/3 dispatch. Cap default 200,000 tokens/day/whole pipeline.
  Cap hit => items queue with status='budget_held', silent, zero compute.
- Mail flood = spam regex + rate limit BEFORE any LLM sees a byte.

## 6. DNS (SUPERSEDED 2026-12-05: no Cloudflare needed - AgentMail native domain DKIM/SPF/DMARC under owner wiring; kept for reference)

Enable Email Routing (it auto-adds the set below; manual equivalents):
  MX  @  13  route1.mx.cloudflare.net.
  MX  @  24  route2.mx.cloudflare.net.
  MX  @  86  route3.mx.cloudflare.net.
  TXT @  "v=spf1 include:_spf.mx.cloudflare.net ~all"
  (merge into existing SPF if one exists; Email Routing requires exclusive
   control of root MX records; names/hosts rotate by CF assignment - accept
   the panel's auto-added values over hand-typed ones)
Then: Routing rules -> Create custom address support -> destination = the
verified AgentMail intake address. Recommended DMARC if absent:
  TXT _dmarc  "v=DMARC1; p=quarantine; pct=100; rua=mailto:dmarc@fluxnimbusai.com"

## 7. Files

  scripts/kaizen_gate0.py     airlock + SQLite schema + selftest (0 tokens)
  scripts/kaizen_outbound.py  gate-4 guard + shadow composer + selftest
  (receiver repo) kaizen/ws_listener.py  WS ingest, shadow mode (PR agentmail-receiver#5)
  docs/KAIZEN_INTAKE_ARCHITECTURE.md  this ADR
  data/kaizen_triage.db       local only, never committed, never public

## 8. Rollout

  R0 (now): pipeline code + selftests on disk; shadow only.
  R1 (owner DNS GO + AgentMail destination): live intake to gate0, all shadow.
  R2 (48h, owner approval): Tier-1 replies sent for real; Tier-2 PRs start.
  R3: TBTS bands consume Verified Signal receipts once #274 laws implement.
