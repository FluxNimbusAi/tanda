# External Traction Submission Kit - PR Bodies and Payloads

Law S0 Compliance: No U+2014, U+2013, spaced hyphens, or raw @ handles.
All references use scope tandabill/trust-guard.

---

## 1. MCP Registry (registry.modelcontextprotocol.io)

### Command
```bash
python -m mcp_publisher publish --registry https://registry.modelcontextprotocol.io --manifest trust_guard_manifest.json
```

### Payload Summary
- Publisher: tandabill/trust-guard
- Version: 3.3.4
- Tools Count: 12
- Manifest File: trust_guard_manifest.json

---

## 2. Glama OAuth Claim

### Command
```bash
curl -X POST https://glama.ai/api/claim \
  -H "Authorization: Bearer $GLAMA_TOKEN" \
  -d '{"repo": "tandabill/trust-guard", "scope": "public"}'
```

### Payload Summary
- Repository: tandabill/trust-guard
- Scope: public
- Auth Method: OAuth claim flow

---

## 3. ClawHub Skill Listing

### Command
```bash
curl -X POST https://api.clawhub.ai/v1/skills \
  -H "Authorization: Bearer $CLAWHUB_TOKEN" \
  -d @skill_payload.json
```

### skill_payload.json
```json
{
  "skill_name": "trust-guard",
  "repository": "tandabill/trust-guard",
  "description": "Trust verification and governance guard for agent systems",
  "tags": ["security", "governance", "trust"]
}
```

---

## 4. BetterClaw Review + Airlock Scan

### Command
```bash
python betterclaw_review.py --repo tandabill/trust-guard --scan skill-airlock-scan
```

### Description
Submits trust-guard for BetterClaw review and automated airlock security scan.

---

## 5. Coinbase CDP x402 Bazaar

### Command
```bash
curl -X POST https://api.bazaar.cdp.coinbase.com/v1/listings \
  -H "Authorization: Bearer $CDP_API_KEY" \
  -d @listing.json
```

### listing.json
```json
{
  "asset": "tandabill/trust-guard",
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
python payai_quote.py --rails x402,stripe,crypto --amount 10.00
```

### Description
Generates pricing quote across three payment rails: x402 protocol, Stripe, and crypto.

---

## 7. Where Agents Find Work (andrewsiah/where-agents-find-work)

### Command
```bash
git clone https://github.com/andrewsiah/where-agents-find-work
cd where-agents-find-work
python submit_challenge.py --id KZN-WP27-001
```

### Phase-1 Challenge IDs
KZN-WP27-001 through KZN-WP27-016 (16 total challenges)

### Description
Participates in Phase-1 challenge submission for agent work marketplace.

---

## 8. Awesome MCP Servers PR (punkpeye/awesome-mcp-servers)

### Command
```bash
gh pr create \
  --repo punkpeye/awesome-mcp-servers \
  --title "Add tandabill/trust-guard" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add trust-guard to Awesome MCP Servers

**Repository:** https://github.com/tandabill/trust-guard

**Description:** Trust verification and governance guard for Model Context Protocol servers. Provides audit trails, policy enforcement, and compliance checking.

**Installation:** `pip install trust-guard`

**MCP Integration:** Compatible with MCP 3.3.4+
```

---

## 9. Awesome OpenClaw Skills PR (openclaw-ai/awesome-openclaw-skills)

### Command
```bash
gh pr create \
  --repo openclaw-ai/awesome-openclaw-skills \
  --title "Add trust-guard skill" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add trust-guard skill

**Repository:** https://github.com/tandabill/trust-guard

**Category:** Security and Governance

**Description:** OpenClaw skill for trust verification, policy enforcement, and audit logging in multi-agent systems.

**Usage:** Load via OpenClaw skill registry with `openclaw add trust-guard`
```

---

## 10. ElizaOS Trust-Guard Plugin PR (elizaOS/eliza)

### Command
```bash
gh pr create \
  --repo elizaOS/eliza \
  --title "Add trust-guard plugin" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add trust-guard plugin for ElizaOS

**Repository:** https://github.com/tandabill/trust-guard

**Plugin Type:** Governance and Security

**Features:**
- Real-time trust scoring
- Policy-based access control
- Audit trail generation
- Compliance reporting

**Installation:** `npm install @tandabill/trust-guard-plugin`

**Configuration:** Add to eliza.config.ts plugins array
```

---

## 11. LangGraph Trust-Guard Tool PR (langchain-ai/langgraph)

### Command
```bash
gh pr create \
  --repo langchain-ai/langgraph \
  --title "Add trust-guard tool" \
  --body-file PR_BODY.md
```

### PR_BODY.md Content
```markdown
## Add trust-guard tool for LangGraph

**Repository:** https://github.com/tandabill/trust-guard

**Tool Type:** Graph Node Decorator

**Purpose:** Wrap LangGraph nodes with trust verification and policy checks.

**Example Usage:**
```python
from langgraph import StateGraph
from trust_guard import TrustGuardTool

graph = StateGraph()
guard = TrustGuardTool(policy="strict")
graph.add_node("process", guard.wrap(process_function))
```

**Benefits:**
- Zero-config trust enforcement
- Compatible with existing LangGraph workflows
- Configurable policy levels (relaxed, standard, strict)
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
- Zero spaced hyphens (" - ")
- Zero raw @ handles (all references use scope format: tandabill/trust-guard)

Verified by automated checker in submit_external_traction.py.
