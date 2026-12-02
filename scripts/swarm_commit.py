#!/usr/bin/env python3
"""swarm_commit.py — zero-friction commit helper (owner law 2026-12-01, 'Zero-Friction Tooling').

Validates EVERYTHING provgate/the merge-lane demands BEFORE you type a git commit,
so no lane ever burns an iteration cap on hook rejections again:
  * Swarm-Card id must match t_[0-9a-f]{8}  (pure hex — t_b6000001 style)
  * staged Receipt-SHA256 computed from the ACTUAL staged blobs (joined git hash-object -w
    digests, sha256 of their concatenation — the convention the ledger verifies)
  * stray files blocked (snapshot data, logs, scratch litter, node_modules, .env*)
  * optional --ci runs `npm run verify:ci` first and refuses to proceed on red
  * composes the 4-key trailer block and runs git commit -F (LF message file)

Usage (from any worktree):
  python .../swarm_commit.py --card t_b6000001 --executed-by "Flux (@ValorEthosBot)" \
      --adjudicated-by "Nimbus (@FluxHermesSubBot)" -m "feat(x): subject" [-m body para]... \
      [--ci] [--dir C:/path/to/worktree] [--dry-run]
  python .../swarm_commit.py --selftest   # prove the 3 guards end-to-end; run after any edit here
Exit 0 = committed; non-zero = blocked with the exact reason printed (fix, don't guess).

STRAY one-line patch law (owner 2026-12-01): when a new pollution class shows up in
`git status`, extend the STRAY regex below in the same commit that cleans it up.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

CARD_RE = re.compile(r"^t_[0-9a-f]{8}$")
STRAY = re.compile(
    r"(^|/)(bill_snapshot\.json|package-lock\.json\.tmp$|.*\.log$|\.mmsg$|\.smsg$|\.powmsg.*$|"
    r"merged_.*\.tsx$|node_modules/|\.env|__pycache__/|scratch/|\.DS_Store$|"
    # t_5cb87c01 one-line patch law: classes observed live in the main-tree working dir
    # 2026-12-01 — Next.js build residue + probe litter + tsbuildinfo + root snapshots/
    r"\.next/|next-env\.d\.ts$|\.?probe_[\w-]+\.txt$|tsconfig\.tsbuildinfo$|snapshots/)",
    re.I,
)


def sh(args, cwd):
    return subprocess.run(args, cwd=str(cwd), capture_output=True, text=True)


def fail(msg, code=2):
    print(f"BLOCKED: {msg}")
    sys.exit(code)


def selftest():
    """Prove the three guards (bad-card / stray-file / clean-receipt) by driving THIS
    script's real CLI inside a throwaway git repo. Stdlib only; needs `git` on PATH.
    Exit 0 = 3/3 PASS; exit 1 = a guard regressed. Run after any edit to this file."""
    import os
    import shutil
    import stat
    import tempfile

    here = Path(__file__).resolve()
    sd = Path(tempfile.mkdtemp(prefix="swarm_commit_selftest_"))

    def git(*args):
        r = sh(["git", *args], sd)
        if r.returncode != 0:
            fail(f"selftest git setup failed: git {' '.join(args)} -> {r.stderr.strip()[:200]}", 4)
        return r.stdout.strip()

    def attempt(card, executed, adjudicated, *msgs, dry=True):
        args = [sys.executable, str(here), "--dir", str(sd), "--card", card,
                "--executed-by", executed, "--adjudicated-by", adjudicated]
        for m in msgs:
            args += ["-m", m]
        if dry:
            args.append("--dry-run")
        return sh(args, sd)

    good = ("t_5cb87c01", "Flux (@ValorEthosBot)", "Nimbus (@FluxHermesSubBot)")
    ok = []
    try:
        if sh(["git", "--version"], sd).returncode != 0:
            fail("selftest needs git on PATH", 4)
        git("init", "-q")
        git("config", "user.name", "swarm-selftest")
        git("config", "user.email", "selftest@swarm.local")
        (sd / "hello.txt").write_text("hello\n", encoding="utf-8", newline="\n")
        git("add", "hello.txt")

        # guard 1 — bad card: malformed hex id AND off-roster identity blocked.
        # 2026-12-02 fixture correction: pre-validator drift made it demand
        # 'Name (@handle)' — but schema.py Executed-By is roster-FIRST (^Flux\b.*)
        # and Adjudicated-By accepts bare `pending`. Positive probes lock that in.
        r1 = attempt("t_deadbeefg", good[1], good[2], "feat: x")
        r1b = attempt(good[0], "worker-9", good[2], "feat: x")
        r1c = attempt(good[0], "Flux", "pending", "feat: x")
        ok.append(("bad-card", r1.returncode != 0 and "card id" in r1.stdout
                   and r1b.returncode != 0 and "Executed-By" in r1b.stdout
                   and r1c.returncode == 0))

        # guard 2 — stray files: every blocked pollution class named in one verdict
        litter = ("debug.log", "next-env.d.ts", ".next/BUILD_ID", ".probe_addrs.txt",
                  "tsconfig.tsbuildinfo", "snapshots/chain.json")
        for f in litter:
            p = sd / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("pollution\n", encoding="utf-8", newline="\n")
        git("add", "-A")
        r2 = attempt(*good, "feat: x")
        ok.append(("stray-file", r2.returncode != 0 and "stray/blocked" in r2.stdout
                   and all(f in r2.stdout for f in litter)))
        git("rm", "-r", "--cached", "-q", "--", *litter)
        for f in litter:
            (sd / f).unlink()

        # guard 3 — clean receipt: real commit; trailer 4-key; receipt recomputed from the
        # commit tree's blob digests (independent readback, same convention the ledger uses)
        r3 = attempt(*good, "feat: swarm_commit selftest", dry=False)
        body = git("log", "-1", "--pretty=%B")
        m = re.search(r"^Receipt-SHA256: ([0-9a-f]{64})$", body, re.M)
        blob = b""
        for f in sorted(git("diff-tree", "-r", "--root", "--no-commit-id",
                            "--name-only", "HEAD").split()):
            blob += git("rev-parse", f"HEAD:{f}").encode()
        ok.append(("clean-receipt", r3.returncode == 0 and "COMMITTED" in r3.stdout
                   and all(k in body for k in (f"Swarm-Card: {good[0]}",
                                               f"Executed-By: {good[1]}",
                                               f"Adjudicated-By: {good[2]}"))
                   and bool(m) and hashlib.sha256(blob).hexdigest() == m.group(1)))

        for name, passed in ok:
            print(f"  {name:<14s} {'PASS' if passed else 'FAIL'}")
        n = sum(1 for _, p in ok if p)
        if n != 3:
            print(f"SELFTEST {n}/3 FAIL — do not commit with a regressed guard")
            sys.exit(1)
        print("SELFTEST 3/3 PASS (guards: bad-card, stray-file, clean-receipt)")
        sys.exit(0)
    finally:
        # git object files are read-only on Windows — chmod then retry
        shutil.rmtree(sd, onerror=lambda fn, path, _e: (os.chmod(path, stat.S_IWRITE), fn(path)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--card", help="kanban id, t_ + exactly 8 hex chars")
    ap.add_argument("--executed-by")
    ap.add_argument("--adjudicated-by")
    ap.add_argument("-m", "--message", action="append",
                    help="subject (first) then body paragraphs; repeat -m per paragraph")
    ap.add_argument("--dir", default=".", help="worktree root")
    ap.add_argument("--ci", action="store_true", help="run npm run verify:ci before committing")
    ap.add_argument("--dry-run", action="store_true", help="validate + show trailer, no commit")
    ap.add_argument("--selftest", action="store_true",
                    help="run the 3 guard proofs in a throwaway git repo and exit")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    missing = [n for n, v in (("--card", a.card), ("--executed-by", a.executed_by),
                              ("--adjudicated-by", a.adjudicated_by),
                              ("-m/--message", a.message)) if not v]
    if missing:
        ap.error("the following arguments are required (or use --selftest): " + ", ".join(missing))
    d = Path(a.dir).resolve()

    if not CARD_RE.match(a.card):
        fail(f"card id '{a.card}' != t_[0-9a-f]{{8}} — re-pin in kanban or use the exact hex id")
    # Grammar must mirror schema.py REQUIRED (the enforcement source).
    # Measured drift 2026-12-02: old pre-validator demanded 'Name (@handle)'
    # for BOTH labels, rejecting bare `pending` that provgate accepts — a
    # stricter pre-validator invents fake gates. Executed-By is roster-first;
    # Adjudicated-By additionally accepts literal `pending`.
    try:
        import importlib.util as _ilu
        _sp = Path(a.dir) / "schema.py"
        _spec = _ilu.spec_from_file_location("_prov_schema", _sp)
        assert _spec is not None and _spec.loader is not None
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _req = dict(_mod.REQUIRED)
        _re_exe, _re_adj = _req["Executed-By"], _req["Adjudicated-By"]
    except Exception:
        _roster = r"(Flux|Nimbus|Harley|Xixi|d3b0m3n|Farrow)"
        _re_exe = re.compile(r"^" + _roster + r"\b.*$", re.DOTALL)
        _re_adj = re.compile(r"^(?:" + _roster + r"\b.*|pending)$", re.DOTALL)
    for label, who, rx in (("Executed-By", a.executed_by, _re_exe),
                           ("Adjudicated-By", a.adjudicated_by, _re_adj)):
        if not rx.match(who):
            fail(f"{label} '{who}' violates schema.py grammar")

    staged = sh(["git", "diff", "--cached", "--name-only"], d).stdout.split()
    if not staged:
        fail("nothing staged — git add your files first (this tool never adds for you)")
    stray = [f for f in staged if STRAY.search(f)]
    if stray:
        fail(f"stray/blocked files staged: {stray} — git rm --cached them (snapshot data lives on "
             "the snapshots branch ONLY; logs/scratch never enter git)")

    joined = b""
    for f in sorted(staged):
        h = sh(["git", "hash-object", "-w", "--", f], d).stdout.strip()
        if len(h) != 40:
            fail(f"hash-object failed for {f}")
        joined += h.encode()
    receipt = hashlib.sha256(joined).hexdigest()

    if a.ci:
        print("running npm run verify:ci ...")
        r = sh(["npm", "run", "verify:ci"], d)
        tail = (r.stdout + r.stderr).strip().splitlines()[-14:]
        print("\n".join(tail))
        if r.returncode != 0:
            fail(f"verify:ci RED (exit {r.returncode}) — fix before commit, never type a green claim")

    msg = "\n\n".join(a.message) + "\n\n" + "\n".join([
        f"Swarm-Card: {a.card}",
        f"Executed-By: {a.executed_by}",
        f"Adjudicated-By: {a.adjudicated_by}",
        f"Receipt-SHA256: {receipt}",
    ]) + "\n"
    print(f"files({len(staged)}): {', '.join(sorted(staged)[:8])}{' …' if len(staged) > 8 else ''}")
    print("RECEIPT-SHA256:", receipt, "(64-hex ✓)" if len(receipt) == 64 else "!!")
    if a.dry_run:
        print("--- dry-run trailer ---\n" + msg)
        sys.exit(0)

    mf = d / ".swarm_commit_msg"
    mf.write_text(msg, encoding="utf-8", newline="\n")
    r = sh(["git", "commit", "-q", "-F", str(mf)], d)
    mf.unlink(missing_ok=True)
    if r.returncode != 0:
        fail(f"commit still rejected (unexpected — schema was pre-validated): {r.stderr.strip()[:300]}", 3)
    tip = sh(["git", "rev-parse", "HEAD"], d).stdout.strip()
    print(f"COMMITTED {tip}")
    print(f"NEXT: git push origin HEAD:refs/heads/<branch> && gh pr create/edit with tail:\n  verify output above + {tip}")


if __name__ == "__main__":
    main()
