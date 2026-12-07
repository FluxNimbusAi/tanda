#!/usr/bin/env python3
"""landed_check.py — post-merge landing verifier (anti-badge-lie gate).

Failure class fixed (v3guru 2026-12-07, item 2): a PR merged into a NON-default
base branch shows the purple MERGED badge forever, while the default branch never
receives the code. Any ledger, cron, or human reading "MERGED" as "LANDED" inherits
a lie. GitHub is not wrong — our reading of it was.

Verdicts:
  LANDED              merged_at set AND merge commit is an ancestor of default branch
  FEATURE_BRANCH_MERGE merged but NOT on default branch  (the #290 class)
  NOT_MERGED          open / closed-unmerged
  UNKNOWN             API/parse failure (exit 4 — never guess)

Exit codes: 0 LANDED | 2 FEATURE_BRANCH_MERGE | 3 NOT_MERGED | 4 UNKNOWN
Requires authenticated `gh` CLI. Stdlib only.
"""
import argparse, json, subprocess, sys


def gh(*args):
    p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "gh api failed")
    return json.loads(p.stdout)


def check(repo: str, pr: int):
    preq = gh(f"repos/{repo}/pulls/{pr}")
    state = preq["state"]
    merged_at = preq.get("merged_at")
    base = preq["base"]["ref"]
    mc = preq.get("merge_commit_sha")
    default = gh(f"repos/{repo}")["default_branch"]

    if not merged_at or not mc:
        return {"verdict": "NOT_MERGED", "pr": pr, "repo": repo, "state": state,
                "base": base, "default_branch": default, "merge_commit": None}

    # base == default is the fast, sound case; otherwise ask git history itself
    if base == default:
        ancestor = True
    else:
        cmp_ = gh(f"repos/{repo}/compare/{mc}...{default}")
        ancestor = cmp_.get("status") in ("ahead", "identical")

    verdict = "LANDED" if ancestor else "FEATURE_BRANCH_MERGE"
    return {"verdict": verdict, "pr": pr, "repo": repo, "state": state,
            "base": base, "default_branch": default, "merge_commit": mc,
            "merged_at": merged_at}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="owner/name")
    ap.add_argument("--pr", type=int, required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        r = check(a.repo, a.pr)
    except Exception as e:
        print(f"UNKNOWN: {e}", file=sys.stderr)
        sys.exit(4)
    print(json.dumps(r, indent=2) if a.json else
          f"{r['verdict']} | {r['repo']}#{r['pr']} base={r['base']} "
          f"default={r['default_branch']} mc={r.get('merge_commit')}")
    sys.exit({"LANDED": 0, "FEATURE_BRANCH_MERGE": 2, "NOT_MERGED": 3}[r["verdict"]])


if __name__ == "__main__":
    main()
