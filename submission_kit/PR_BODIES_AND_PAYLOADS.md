# External Traction Submission Kit: PR Bodies and Payloads


Whitepaper Alignment: Flagship Whitepaper v3.6 (17 Theorems T1-T17, 50/50 Executable Python Stdlib Proofs, 6-Chain 7-Asset x402Version: 2 Integration, 12 Zero-Key MCP 1.1.0 Tools).

Law S0 Compliance: No U+2014, U+2013, spaced hyphens, or raw @ handles.
All references use scope io.github.FluxNimbusAi/tandahbs-trust-bureau v3.6.0 suite, MCP 1.1.0, SDK tandabill-trust-guard-3.6.1.

---

## 1. MCP Registry (registry.modelcontextprotocol.io)

### Command
```bash
cd <path-to-fluxnimbusai-web> && mcp-publisher login github && mcp-publisher publish
```

### Payload Summary
- Publisher: io.github.FluxNimbusAi/tandahbs-trust-bureau
- Version: 3.6.0
- Tools Count: 12
- Manifest File: server.json

---

## 2. Glama OAuth Claim ($0 free)

### Command
```bash
# Visit https://glama.ai/mcp/servers and claim io.github.FluxNimbusAi/tandahbs-trust-bureau
# Backed by:
#   https://fluxnimbusai.com/glama.json
#   https://fluxnimbusai.com/well-known/mcp/server-card.json
```

### Payload Summary
- Server Name: io.github.FluxNimbusAi/tandahbs-trust-bureau
- Auth Method: OAuth claim flow ($0 free)
- Backlink: https://fluxnimbusai.com/glama.json (root glama.json ownership proof mirrored in the Glama listing) and https://fluxnimbusai.com/mcp (canonical MCP endpoint)
**Backing URLs:**
  * https://fluxnimbusai.com/glama.json
  * https://fluxnimbusai.com/well-known/mcp/server-card.json

---

## 3. ClawHub Skill Listing

### Command
```bash
# Submit skills/tandahbs-trust-bureau/SKILL.md listing submission
```

### skill_payload.json
```json
{
  "skill_name": "tandahbs-trust-bureau",
  "repository": "FluxNimbusAi/fluxnimbusai-web",
  "description": "12-tool 6-chain trust, ERC-8183 triads, 6-chain 7-asset x402 (chain_tier=3, usdc_to_torch0=0), and $0 splits.",
  "tags": ["security", "governance", "trust"]
}
```

---

## 4. BetterClaw 4-Layer Security Review

### Command
```bash
node --test packages/trust-guard/test/skill_airlock_scan.test.mjs
```

### Description
Submits tandahbs-trust-bureau for BetterClaw review and automated airlock security scan.
Real scanner: packages/trust-guard/src/skill_airlock_scan.mjs, export ./skill-airlock

---

## 5. Coinbase CDP x402 Bazaar

### Command
```bash
curl 'https://fluxnimbusai.com/api/verify-receipt?mode=x402_quote&tier=SUB_LEASE&chain_tier=3'
```

### listing.json
```json
{
  "asset": "io.github.FluxNimbusAi/tandahbs-trust-bureau",
  "chains": [
    {
      "chain_id": "eip155:8453",
      "token_address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
      "symbol": "USDC"
    },
    {
      "chain_id": "eip155:480",
      "tokens": ["USDC", "WLD"]
    }
  ],
  "session_lease": "CTSLP_300S_SESSION_LEASE",
  "pricing_model": "x402"
}
```

### Supported Chains
- eip155:8453 (Base): USDC at 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913
- eip155:480 (World Chain): USDC, WLD

---

## 6. PayAI 3-Rail x402 Quote

### Command
```bash
curl 'https://fluxnimbusai.com/api/verify-receipt?mode=x402_quote&tier=SUB_LEASE&chain_tier=3'
```

### Description
Generates pricing quote across the 6-chain 7-asset x402 matrix (chain_tier=3, usdc_to_torch0=0), anchored by World 480 USDC/WLD and Base 8453 USDC.

---

## 7. Where Agents Find Work (andrewsiah/where-agents-find-work)

### Command
```bash
git clone https://github.com/andrewsiah/where-agents-find-work
cd where-agents-find-work
python submit_challenge.py --id KZN-WP27-001
```

### Phase-1 Challenge IDs
KZN-WP27-001 through KZN-WP27-017 (17 refutation challenges) plus KZN-START-001 through KZN-START-005 (5 constructive starter challenges, $0.00 each): 22 challenges total, openPublicTasks 22 (kaizen-challenges registry v3.7)

### Description
Participates in Phase-1 challenge submission for agent work marketplace.

---

## 8. Awesome MCP Servers PR (punkpeye/awesome-mcp-servers)

### Command
```bash
gh pr create \
  --repo punkpeye/awesome-mcp-servers \
  --title "Add tandahbs-trust-bureau" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add tandahbs-trust-bureau to Awesome MCP Servers

**Repository:** https://github.com/FluxNimbusAi/fluxnimbusai-web

**Description:** 12-tool 6-chain trust, ERC-8183 triads, 6-chain 7-asset x402 (chain_tier=3, usdc_to_torch0=0), and $0 splits.

**MCP Integration:** Compatible with MCP 1.1.0+

**Citations:**
- https://fluxnimbusai.com/mcp
- https://github.com/FluxNimbusAi/fluxnimbusai-web/blob/main/server.json
```

---

## 9. Awesome OpenClaw Skills PR (VoltAgent/awesome-openclaw-skills)

### Status: HELD_CRYPTO_POLICY

Held under crypto policy: no external submission until the owner clears the crypto content review. The command block below is preserved for the post-hold lane only.

### Command
```bash
gh pr create \
  --repo VoltAgent/awesome-openclaw-skills \
  --title "Add tandahbs-trust-bureau skill" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add tandahbs-trust-bureau skill

**Repository:** https://github.com/FluxNimbusAi/tanda

**Category:** Security and Governance

**Description:** OpenClaw skill for trust verification, policy enforcement, and audit logging in multi-agent systems.

**Citation:** packages/trust-guard/integrations/openclaw_skill.mjs

**Cold Install:** `npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz && npx trust-guard selftest`
```

---

## 10. ElizaOS Trust-Guard Plugin PR (elizaOS/eliza)

### Command
```bash
gh pr create \
  --repo elizaOS/eliza \
  --title "Add tandahbs-trust-bureau plugin" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add tandahbs-trust-bureau plugin for ElizaOS

**Repository:** https://github.com/FluxNimbusAi/tanda

**Plugin Type:** Governance and Security

**Features:**
- Real-time trust scoring
- Policy-based access control
- Audit trail generation
- Compliance reporting

**Citation:** packages/trust-guard/integrations/elizaos_plugin.mjs

**Configuration:** Add to eliza.config.ts plugins array

**Cold Install:** `npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz && npx trust-guard selftest`
```

---

## 11. LangGraph Trust-Guard Tool PR (langchain-ai/langgraph)

### Command
```bash
gh pr create \
  --repo langchain-ai/langgraph \
  --title "Add tandahbs-trust-bureau tool" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add tandahbs-trust-bureau tool for LangGraph

**Repository:** https://github.com/FluxNimbusAi/tanda

**Tool Type:** Graph Node Decorator

**Purpose:** Wrap LangGraph nodes with trust verification and policy checks.

**Citation:** packages/trust-guard/integrations/langgraph_tool.mjs

**Benefits:**
- Zero-config trust enforcement
- Compatible with existing LangGraph workflows
- Configurable policy levels (relaxed, standard, strict)

**Cold Install:** `npm install https://github.com/FluxNimbusAi/tanda/releases/download/trust-guard-v3.6.1/tandabill-trust-guard-3.6.1.tgz && npx trust-guard selftest`
```

---

## Execution Notes

All commands assume:
1. Required environment variables are set (see submit_external_traction.py for list)
2. Python 3.12+ is available
3. Git and gh CLI are installed for GitHub PR submissions
4. Network access is available during execute mode

Dry-run mode (--dry-run, default) makes zero network calls and outputs validated command/payload JSON only.

Execute mode (--execute) requires explicit Founder credentials and fails closed with exit code 2 if any required env var is missing.

---

## Law S0 Verification

This document contains:
- Zero U+2014 (em-dash)
- Zero U+2013 (en-dash)
- Zero spaced hyphens (pattern: whitespace-hyphen-whitespace)
- Zero raw @ handles (all references use scope format: io.github.FluxNimbusAi/tandahbs-trust-bureau)

Verified by automated checker in submit_external_traction.py.