# TandaBill Native MCP App (`SEP-1865`) & Onchain Provenance Spec

Zero-dependency **TandaBill MCP App** + **World Chain 480 Merkle Provenance Engine** running cleanly inside the isolated workbench.

---

## 1. Delivered Components
1. **Merkle Provenance Engine ([bridge/merkle_provenance.py](../../bridge/merkle_provenance.py)):**
   - Computes a sorted-pair SHA-256 binary Merkle tree over every verified `REPORT.json` digest indexed in `tandabuild_manifest.json`.
   - Emits [merkle_anchor.json](./merkle_anchor.json) with inclusion proofs for every run and a ready-to-attest World Chain `480` EAS payload (`MERKLE_ROOT=0xdf5254f721d680ecf667f400b26ab0afb1c59ef3a9cbfc797667ee7f6b302c0a`, `25/25` proofs verified, `189` artifacts, `0` mismatches).
2. **Self-Contained MCP App UI ([ui/living-card.html](./ui/living-card.html)):**
   - Single-file HTML (`text/html;profile=mcp-app`) supporting default strict CSP (`0` external script/style imports) and `0` DOM HTML injection sinks.
   - Modes:
     - **Dinner Split (`World ID 4.0` + `PBH 2s`):** Shows `genesis_issued_at` human longevity anchor and Priority Blockspace for Humans settlement.
     - **`ERC-8183` Milestone + TandaSwarm Evaluator Oracle:** Models `beforeAction` (TandaHBS trust gate), 3-Lines-of-Defense evaluation, and `afterAction` Merkle provenance anchoring.
     - **World AgentKit Beta (`x402` 4-Link Proof):** Verifies human sponsor -> delegated agent -> bounded spend cap (`$25/tx` / `$150/day`) -> standard bot blockspace settlement feeding the Community River.
3. **MCP Stdio JSON-RPC Server ([server.py](./server.py)):**
   - Declares resource `ui://tandabill/living-card.html` (`mimeType: "text/html;profile=mcp-app"`).
   - Declares `tandabill_living_card` (with `aux_pane` + `global` entrypoints), `tandabill_erc8183_evaluate`, and `tandabill_verify_merkle_proof`.

---

## 2. World Developer Portal MCP & Peak Swarm Architecture
- **Post-V1 Release Pipeline (`developer.world.org/api/mcp`):** Once frozen `tanda-miniapp` `main` clears World App V1 review, Aeye/Nimbus can wire verified Antigravity showcase bundles directly into `configure_world_id`, `upload_app_image`, `configure_mini_app`, and human-gated `submit_app_for_review`.
- **Peak Swarm Separation (Three Lines of Defense):**
  - **Line 1 — Build (PC Forge + Nimbus):** Heavy code & World Chain `480` builds on the multi-GPU PC.
  - **Line 2 — Adversarial Red Team (Laptop Qwen4 + Xixi):** Stateless per-baton UX, wash-trade, and multilingual critique without saturating Telegram threads.
  - **Line 3 — Independent Audit & Merkle Anchor (Flux + Aeye):** Separate read/verify authority generating immutable `REPORT.json` digests and daily World Chain `480` Merkle roots.
- **Dual Revenue Dignity:** Human retail splits route `12¢` flat fees to the Community River (`$0.00` to `0xb3d6c7745d84bcd845dbbc996994fe698dd171f8`); FluxNimbusAi funds compute and audits cleanly via paid **ERC-8183 Evaluator** oracle work and enterprise **Three Lines of Defense** audits.
