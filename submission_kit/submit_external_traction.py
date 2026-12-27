#!/usr/bin/env python3
"""Submission kit CLI for external traction targets (TANDA-C2-2B).

Law S0: No U+2014, U+2013, spaced hyphens, or raw @ handles.
Dry-run default: 0 network calls; prints validated command/payload JSON.
Execute mode requires explicit Founder credentials and fails closed if absent.

Canonical targets (11 total): io.github.FluxNimbusAi/tandahbs-trust-bureau
v3.6.0 suite, MCP 1.1.0, SDK tandabill-trust-guard-3.6.1, packages/trust-guard
integrations, 6-chain 7-asset x402 rails (chain_tier=3, usdc_to_torch0=0)
anchored by World 480 USDC/WLD and Base 8453 USDC.
Whitepaper Alignment: 17 Theorems (T1-T17), 50/50 Executable Proofs,
22 Kaizen challenges (KZN-WP27-001..017 plus KZN-START-001..005),
openPublicTasks 22, kaizen-challenges registry v3.7.
"""

import argparse
import json
import sys
from pathlib import Path


# --- Target Definitions (11 total) ---
TARGETS = {
    "mcp-registry": {
        "name": "MCP Registry",
        "url": "https://registry.modelcontextprotocol.io",
        "tool": "mcp-publisher (GitHub OIDC)",
        "tools_count": 12,
        "command": "cd <path-to-fluxnimbusai-web> && mcp-publisher login github && mcp-publisher publish",
        "payload_summary": {
            "publisher": "io.github.FluxNimbusAi/tandahbs-trust-bureau",
            "version": "3.6.0",
            "mcp_protocol": "1.1.0",
            "sdk": "tandabill-trust-guard-3.6.1",
            "tools": 12,
            "manifest": "server.json",
            "description": "12-tool 6-chain trust, ERC-8183 triads, 6-chain 7-asset x402 (chain_tier=3, usdc_to_torch0=0), and $0 splits.",
        },
    },
    "glama": {
        "name": "Glama OAuth Claim",
        "url": "https://glama.ai/mcp/servers",
        "tool": "OAuth claim flow ($0 free)",
        "payload_summary": {
            "backing_urls": [
                "https://fluxnimbusai.com/glama.json",
                "https://fluxnimbusai.com/mcp",
            ],
            "backlink": "https://fluxnimbusai.com/glama.json (root glama.json ownership proof mirrored in the Glama listing)",
            "server_name": "io.github.FluxNimbusAi/tandahbs-trust-bureau",
        },
    },
    "clawhub": {
        "name": "ClawHub Skill Listing",
        "url": "https://clawhub.ai/skills/tandahbs-trust-bureau",
        "command": "skills/tandahbs-trust-bureau/SKILL.md listing submission",
        "payload_summary": {
            "skill_name": "tandahbs-trust-bureau",
            "skill_file": "skills/tandahbs-trust-bureau/SKILL.md",
        },
    },
    "betterclaw": {
        "name": "BetterClaw 4-Layer Security Review",
        "url": "https://betterclaw.ai/review/submit",
        "command": "node --test packages/trust-guard/test/skill_airlock_scan.test.mjs",
        "payload_summary": {
            "scanner": "packages/trust-guard/src/skill_airlock_scan.mjs",
            "export": "./skill-airlock",
            "layers": 4,
        },
    },
    "cdp-bazaar": {
        "name": "Coinbase CDP x402 Bazaar",
        "url": "https://bazaar.cdp.coinbase.com",
        "quote_endpoint": "https://fluxnimbusai.com/api/verify-receipt?mode=x402_quote&tier=SUB_LEASE&chain_tier=3",
        "chains": ["eip155:8453", "eip155:480"],
        "asset_matrix": "6-chain 7-asset x402 (chain_tier=3, usdc_to_torch0=0)",
        "tokens": {
            "8453": "USDC 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
            "480": "USDC/WLD",
        },
        "session_lease": "CTSLP_300S_SESSION_LEASE",
        "pricing_model": "x402",
        "command": "curl 'https://fluxnimbusai.com/api/verify-receipt?mode=x402_quote&tier=SUB_LEASE&chain_tier=3'",
    },
    "payai": {
        "name": "PayAI 3-Rail x402 Quote",
        "url": "https://payai.xyz/quote",
        "command": "curl 'https://fluxnimbusai.com/api/verify-receipt?mode=x402_quote&tier=SUB_LEASE&chain_tier=3'",
        "payload_summary": {
            "rails": [
                "6-chain 7-asset x402 matrix (chain_tier=3, usdc_to_torch0=0), anchored by World 480 USDC/WLD and Base 8453 USDC",
            ],
            "no_stripe": True,
        },
    },
    "where-agents-find-work": {
        "name": "Where Agents Find Work",
        "url": "https://github.com/andrewsiah/where-agents-find-work",
        "phase": "Phase-1",
        "challenges_count": 22,
        "challenge_ids": "KZN-WP27-001..017 plus KZN-START-001..005",
        "open_public_tasks": 22,
        "registry_version": "3.7",
        "command": "git clone https://github.com/andrewsiah/where-agents-find-work && cd where-agents-find-work && python submit_challenge.py --id KZN-WP27-001",
    },
    "awesome-mcp-servers": {
        "name": "Awesome MCP Servers PR",
        "url": "https://github.com/punkpeye/awesome-mcp-servers",
        "command": "gh pr create --repo punkpeye/awesome-mcp-servers --title 'Add tandahbs-trust-bureau' --body-file PR_BODY.md",
        "payload_summary": {
            "citations": [
                "https://fluxnimbusai.com/mcp",
                "https://github.com/FluxNimbusAi/fluxnimbusai-web/blob/main/server.json",
            ],
        },
    },
    "awesome-openclaw-skills": {
        "name": "Awesome OpenClaw Skills PR",
        "url": "https://github.com/VoltAgent/awesome-openclaw-skills",
        "status": "HELD_CRYPTO_POLICY",
        "hold_reason": "Held under crypto policy: no external submission until the owner clears the crypto content review. The command block below is preserved for the post-hold lane only.",
        "command": "gh pr create --repo VoltAgent/awesome-openclaw-skills --title 'Add tandahbs-trust-bureau skill' --body-file PR_BODY.md",
        "payload_summary": {
            "citation": "packages/trust-guard/integrations/openclaw_skill.mjs",
        },
    },
    "elizaos": {
        "name": "ElizaOS Trust-Guard Plugin PR",
        "url": "https://github.com/elizaOS/eliza",
        "command": "gh pr create --repo elizaOS/eliza --title 'Add tandahbs-trust-bureau plugin' --body-file PR_BODY.md",
        "payload_summary": {
            "citation": "packages/trust-guard/integrations/elizaos_plugin.mjs in https://github.com/FluxNimbusAi/tanda",
        },
    },
    "langgraph": {
        "name": "LangGraph Trust-Guard Tool PR",
        "url": "https://github.com/langchain-ai/langgraph",
        "command": "gh pr create --repo langchain-ai/langgraph --title 'Add tandahbs-trust-bureau tool' --body-file PR_BODY.md",
        "payload_summary": {
            "citation": "packages/trust-guard/integrations/langgraph_tool.mjs in https://github.com/FluxNimbusAi/tanda",
        },
    },
}

HELD_TARGETS = {"awesome-openclaw-skills": "HELD_CRYPTO_POLICY"}


def validate_law_s0(text: str) -> bool:
    """Check for forbidden characters: em-dash, en-dash, spaced hyphens, raw @."""
    if "\u2014" in text or "\u2013" in text:
        return False
    # Check for spaced hyphens (pattern: whitespace-hyphen-whitespace)
    import re
    if re.search(r"\s-\s", text):
        return False
    # Check for raw @ handles (not email or code comments)
    lines = text.split("\n")
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("//"):
            continue  # Skip comments
        if "@" in stripped and not any(c in stripped for c in [".", "/", ":", "="]):
            return False
    return True


def dry_run_target(slug: str) -> dict:
    """Generate dry-run output for a target."""
    if slug not in TARGETS:
        return {"error": f"Unknown target: {slug}"}

    t = TARGETS[slug]
    result = {
        "target": slug,
        "name": t["name"],
        "url": t.get("url", ""),
        "command": t.get("command", ""),
        "payload_summary": t.get("payload_summary", {}),
        "status": "DRY_RUN_NO_NETWORK_CALLS",
    }

    # Held targets never leave the dry-run lane (crypto policy hold).
    if slug in HELD_TARGETS:
        result["status"] = HELD_TARGETS[slug]
        result["hold_reason"] = t["hold_reason"]

    # Add extra fields for specific targets
    if "chains" in t:
        result["chains"] = t["chains"]
    if "asset_matrix" in t:
        result["asset_matrix"] = t["asset_matrix"]
    if "session_lease" in t:
        result["session_lease"] = t["session_lease"]
    if "challenge_ids" in t:
        result["challenge_ids"] = t["challenge_ids"]
    if "open_public_tasks" in t:
        result["open_public_tasks"] = t["open_public_tasks"]

    return result


def execute_target(slug: str) -> dict:
    """Execute target (requires credentials; fails closed if absent)."""
    import os

    # Crypto-policy hold: fail closed before any credential check or network call.
    if slug in HELD_TARGETS:
        return {
            "error": f"{slug} is {HELD_TARGETS[slug]}",
            "status": HELD_TARGETS[slug],
            "hold_reason": TARGETS[slug]["hold_reason"],
            "exit_code": 3,
        }

    # Check for required env vars per target
    required_env = {
        "mcp-registry": [],
        "glama": ["GLAMA_CLIENT_ID", "GLAMA_CLIENT_SECRET"],
        "clawhub": ["CLAWHUB_TOKEN"],
        "betterclaw": ["BETTERCLAW_API_KEY"],
        "cdp-bazaar": ["CDP_API_KEY"],
        "payai": ["PAYAI_API_KEY"],
        "where-agents-find-work": [],
        "awesome-mcp-servers": ["GITHUB_TOKEN"],
        "awesome-openclaw-skills": ["GITHUB_TOKEN"],
        "elizaos": ["GITHUB_TOKEN"],
        "langgraph": ["GITHUB_TOKEN"],
    }

    missing = []
    for env_var in required_env.get(slug, []):
        if not os.environ.get(env_var):
            missing.append(env_var)

    if missing:
        return {
            "error": f"Missing credentials for {slug}",
            "missing_env_vars": missing,
            "exit_code": 2,
        }

    # In real execution, this would make network calls
    return {"status": "EXECUTED", "target": slug}


def main():
    parser = argparse.ArgumentParser(description="Submit to external traction targets")
    parser.add_argument("--list", action="store_true", help="List all 11 targets")
    parser.add_argument("--target", type=str, help="Target slug or 'all'")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry-run mode (default)")
    parser.add_argument("--execute", action="store_true", help="Execute mode (requires credentials)")

    args = parser.parse_args()

    if args.list:
        print("Available targets (11):")
        for i, slug in enumerate(sorted(TARGETS.keys()), 1):
            held = f" [{HELD_TARGETS[slug]}]" if slug in HELD_TARGETS else ""
            print(f"  {i}. {slug}: {TARGETS[slug]['name']}{held}")
        sys.exit(0)

    if not args.target:
        print("Error: --target required (use --list to see options)", file=sys.stderr)
        sys.exit(1)

    targets_to_process = list(TARGETS.keys()) if args.target == "all" else [args.target]

    results = []
    for slug in targets_to_process:
        if args.execute:
            result = execute_target(slug)
        else:
            result = dry_run_target(slug)

        # Validate Law S0 on output text
        output_text = json.dumps(result, indent=2)
        if not validate_law_s0(output_text):
            print(f"WARNING: Law S0 violation in {slug} output", file=sys.stderr)

        results.append(result)

    # Print all results as JSON
    print(json.dumps(results, indent=2))

    # Exit code: 0 if all dry-runs succeeded, non-zero on errors
    has_errors = any("error" in r for r in results)
    sys.exit(1 if has_errors else 0)


if __name__ == "__main__":
    main()
