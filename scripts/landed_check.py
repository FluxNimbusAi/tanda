#!/usr/bin/env python3
"""landed_check.py — post-merge landing verifier (anti-badge-lie gate).

Failure classes fixed (v3guru 2026-12-07, item 2):
  A  a PR merged into a NON-default base branch shows the purple MERGED badge
     forever, while the default branch never receives the code (miniapp#290).
     GitHub is not wrong — our reading of "MERGED" as "LANDED" was.
  C  a PR closed as "SUPERSEDED" whose promised content never landed anywhere
     (tanda#290): a supersession claim is a CONTENT claim, not a state claim.

Verdicts:
  LANDED                    merged_at set AND merge commit is an ancestor of default
  FEATURE_BRANCH_MERGE      merged but NOT on default branch  (the miniapp#290 class)
  NOT_MERGED                open
  CLOSED_LANDED_ELSEWHERE   closed-unmerged, every promised addition present on default
  CLOSED_PARTIAL            closed-unmerged, mixed/drift — needs a human diff pass
  CLOSED_LOST               closed-unmerged, promised content absent from default
                            (the tanda#290 class)
  UNKNOWN                   API/parse failure (exit 4 — never guess)

Merged verdicts carry a `lineage` field: squash merges (the fleet vehicle per
bridge/BUS_INTEGRITY_20261205.md) keep the badge honest but break head-SHA
ancestry on purpose — receipts must be matched by blob/content, never by SHA.

Exit codes: 0 LANDED|CLOSED_LANDED_ELSEWHERE | 2 FEATURE_BRANCH_MERGE|CLOSED_LOST|
CLOSED_PARTIAL | 3 NOT_MERGED (open) | 4 UNKNOWN.
Requires authenticated `gh` CLI. Stdlib only.
Usage: landed_check.py --repo owner/name --pr N [--json] | landed_check.py --selftest
"""
import argparse, hashlib, json, subprocess, sys
from urllib.parse import quote

EXIT_MAP = {"LANDED": 0, "CLOSED_LANDED_ELSEWHERE": 0, "FEATURE_BRANCH_MERGE": 2,
            "CLOSED_LOST": 2, "CLOSED_PARTIAL": 2, "NOT_MERGED": 3}


def gh(*args):
    p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "gh api failed")
    return json.loads(p.stdout)


def fetch_default_file(repo, path, ref):
    """Raw bytes of path@ref via contents API; None on 404; raise otherwise.
    Bytes (not text=True) so CRLF never gets rewritten before blob hashing."""
    p = subprocess.run(["gh", "api", f"repos/{repo}/contents/{quote(path, safe='/')}",
                        "-X", "GET",  # gh api defaults to POST once -f fields are present
                        "-H", "Accept: application/vnd.github.raw", "-f", f"ref={ref}"],
                       capture_output=True)
    if p.returncode != 0:
        err = (p.stderr or b"").decode("utf-8", "replace")
        if "404" in err or "Not Found" in err:
            return None
        raise RuntimeError(err.strip() or "gh api raw failed")
    return p.stdout


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def added_lines(patch_text: str):
    """ '+'-side of a unified patch, whitespace-stripped. Noise floor: additions
    under 4 chars or without a letter/digit are structural punctuation (JSON
    re-serialization churn like a bare '}') and prove nothing about intent."""
    out = []
    for ln in patch_text.splitlines():
        if ln.startswith("+") and not ln.startswith("+++"):
            s = ln[1:].strip()
            if len(s) >= 4 and any(ch.isalnum() for ch in s):
                out.append(s)
    return out


def classify(per_file):
    vals = {f["verdict"] for f in per_file}
    if "ABSENT" in vals:
        return "CLOSED_LOST"
    if vals <= {"PRESENT", "BLOB_MATCH", "DELETED_GONE"}:
        return "CLOSED_LANDED_ELSEWHERE"
    return "CLOSED_PARTIAL"


def closed_audit(repo, pr, base, default):
    """Content audit for closed-unmerged PRs: every promised addition must be
    findable on the default branch, or the 'superseded' claim is false.
    Heuristic is addition-presence (line-level, strip-compared); drift that
    kept the words yields PRESENT, which is the honest minimum — the gate
    exists to catch content that VANISHED, not style that moved."""
    files = gh(f"repos/{repo}/pulls/{pr}/files", "-X", "GET", "-f", "per_page=100")
    if not files:
        return {"verdict": "CLOSED_PARTIAL", "pr": pr, "repo": repo, "state": "closed",
                "base": base, "default_branch": default, "merge_commit": None,
                "audit": [], "note": "no changed files reported by API"}
    per_file = []
    for f in files:
        path, status = f["filename"], f["status"]
        entry = {"file": path, "status": status}
        raw = fetch_default_file(repo, path, default)
        if status == "removed":
            entry["verdict"] = "DELETED_GONE" if raw is None else "MIXED"
        elif raw is None:
            entry["verdict"] = "ABSENT"
        elif f.get("patch"):
            lines = added_lines(f["patch"])
            have = {l.strip() for l in raw.decode("utf-8", "replace").splitlines()}
            hits = sum(1 for l in lines if l in have)
            entry["added_hits"] = f"{hits}/{len(lines)}"
            entry["verdict"] = ("PRESENT" if hits == len(lines) else
                                "ABSENT" if hits == 0 else "MIXED")
        elif f.get("sha") == git_blob_sha(raw):
            entry["verdict"] = "BLOB_MATCH"
        else:
            entry["verdict"] = "MIXED"
        per_file.append(entry)
    return {"verdict": classify(per_file), "pr": pr, "repo": repo, "state": "closed",
            "base": base, "default_branch": default, "merge_commit": None,
            "audit": per_file}


def check(repo, pr):
    preq = gh(f"repos/{repo}/pulls/{pr}")
    state = preq["state"]
    merged_at = preq.get("merged_at")
    base = preq["base"]["ref"]
    mc = preq.get("merge_commit_sha")
    head = preq["head"]["sha"]
    default = gh(f"repos/{repo}")["default_branch"]

    if not merged_at or not mc:
        if state == "open":
            return {"verdict": "NOT_MERGED", "pr": pr, "repo": repo, "state": state,
                    "base": base, "default_branch": default, "merge_commit": None}
        return closed_audit(repo, pr, base, default)

    # base == default is the fast, sound case; otherwise ask git history itself
    if base == default:
        ancestor = True
    else:
        cmp_ = gh(f"repos/{repo}/compare/{mc}...{default}")
        ancestor = cmp_.get("status") in ("ahead", "identical")

    try:  # lineage disclosure — see module docstring
        cmp_h = gh(f"repos/{repo}/compare/{head}...{default}")
        lineage = ("head-on-default" if cmp_h.get("status") in ("ahead", "identical")
                   else "squash-or-rebase: head SHA not on default (match receipts by content)")
    except RuntimeError:
        lineage = "unknown"

    verdict = "LANDED" if ancestor else "FEATURE_BRANCH_MERGE"
    return {"verdict": verdict, "pr": pr, "repo": repo, "state": state,
            "base": base, "default_branch": default, "merge_commit": mc,
            "merged_at": merged_at, "lineage": lineage}


def selftest():
    """Offline guards, no network: patch parsing, classification, exit map,
    and our git blob-hash framing checked against the real `git hash-object`."""
    fails = []
    al = added_lines("--- a\n+++ b\n+keep me\n+  spaced  \n context\n-drop me\n++x\n+}\n")
    if al != ["keep me", "spaced"]:
        fails.append(f"added_lines -> {al!r}")
    for per_file, want in [
        ([{"file": "a", "verdict": "PRESENT"}], "CLOSED_LANDED_ELSEWHERE"),
        ([{"file": "a", "verdict": "PRESENT"}, {"file": "b", "verdict": "ABSENT"}], "CLOSED_LOST"),
        ([{"file": "a", "verdict": "MIXED"}], "CLOSED_PARTIAL"),
        ([{"file": "a", "verdict": "DELETED_GONE"}, {"file": "b", "verdict": "BLOB_MATCH"}],
         "CLOSED_LANDED_ELSEWHERE"),
        ([{"file": "a", "verdict": "ABSENT"}, {"file": "b", "verdict": "MIXED"}], "CLOSED_LOST"),
    ]:
        got = classify(per_file)
        if got != want:
            fails.append(f"classify {per_file} -> {got}, want {want}")
    if set(EXIT_MAP) != {"LANDED", "CLOSED_LANDED_ELSEWHERE", "FEATURE_BRANCH_MERGE",
                         "CLOSED_LOST", "CLOSED_PARTIAL", "NOT_MERGED"}:
        fails.append("EXIT_MAP verdict coverage drifted")
    if git_blob_sha(b"") != "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391":
        fails.append("git_blob_sha empty-file constant mismatch")
    try:
        sample = b"probe \xc3\xa9 line\nsecond\n"
        p = subprocess.run(["git", "hash-object", "--stdin"], input=sample,
                           capture_output=True)
        if p.returncode == 0 and p.stdout.decode().strip() != git_blob_sha(sample):
            fails.append("git_blob_sha disagrees with git hash-object")
    except FileNotFoundError:
        pass  # git absent: constant check above already gates the framing
    for f in fails:
        print(f"SELFTEST FAIL: {f}", file=sys.stderr)
    print("SELFTEST PASS" if not fails else f"SELFTEST FAILED x{len(fails)}")
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", help="owner/name")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.repo or a.pr is None:
        ap.error("--repo and --pr are required unless --selftest")
    try:
        r = check(a.repo, a.pr)
    except Exception as e:
        print(f"UNKNOWN: {e}", file=sys.stderr)
        sys.exit(4)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(f"{r['verdict']} | {r['repo']}#{r['pr']} base={r['base']} "
              f"default={r['default_branch']} mc={r.get('merge_commit')}")
        if r.get("lineage"):
            print(f"  lineage: {r['lineage']}")
        for f in r.get("audit", []):
            print(f"  {f['file']} [{f['status']}] {f.get('added_hits', '')} -> {f['verdict']}")
    sys.exit(EXIT_MAP[r["verdict"]])


if __name__ == "__main__":
    main()
