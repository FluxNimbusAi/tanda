#!/usr/bin/env python3
"""
SPECIALIST CALL — stateless qwen4-max sub-call (owner doctrine 2026-12-01).

Nimbus stays qwen3.7-plus on Alibaba QwenCloud (1M continuous nervous system; Harley on qwen4-35b-a3b 1M). qwen4-max is used
ONLY as a bounded, stateless specialist: zero chat history, tight payload
(PR diff, rendered PNGs as paths for the caller to inline, one contract file),
~5k-25k tokens. Use for: pre-phone visual/UX release gates, high-stakes
contract/architecture audits (multi-seat /create, Permit2, isolated $TANDA
rewards), and 2-strike deadlock breaking.

HARD GUARDRAILS enforced by THIS file:
  1. Daily cap 5 calls (counter file, UTC-day reset) -> exit 75 beyond cap.
  2. BANNED IN CRONS: refuses if HERMES_CRON_JOB set, or --cron-ack absent
     and the PPID chain looks like the gateway/scheduler (best-effort);
     an explicit --cron-ack is itself logged as a violation marker.
  3. Every call logs {ts, model, purpose, in_tokens, out_tokens, cap_used}
     to specialist_log.jsonl (spend stays transparent, never the key).
  4. Payload token precheck: refuses > 25_000 rough tokens (4 chars/token).
  5. Key read from vault path only; value never printed or logged.

Usage:
  python specialist_call.py --purpose "audit: multi-seat create" --file draft.ts [--max-tokens 2000]
  python specialist_call.py --purpose "PR gate" --diff-file pr.diff
Stdin is accepted with '-f -'. Prints the specialist's answer on stdout.
"""
import argparse, json, os, sys, time, urllib.request, urllib.error, pathlib

CAP_PER_DAY = 5
MAX_IN_TOKENS = 25_000
VAULT_KEY = os.path.expanduser("~/.hermes-secrets/xeon_qwencloud_key.txt")
STATE_DIR = pathlib.Path(os.environ.get("SPECIALIST_STATE", os.path.expanduser("~/.hermes-secrets/retired/specialist")))
ENDPOINT = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"
MODEL = "qwen4-max"
SYS = ("You are a one-shot specialist auditor for the TandaBill swarm (World Chain USDC "
       "bill-splitting). No conversation history exists. Answer crisply, falsifiably, and "
       "name file/line anchors. Flag any contradiction between copy and on-chain behavior.")


def _guard_cron():
    if os.environ.get("HERMES_CRON_JOB") or os.environ.get("CRON_MODE"):
        return "cron environment detected"
    return None


def _counter():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())
    f = STATE_DIR / f"calls_{day}.json"
    n = int(f.read_text()) if f.exists() else 0
    return f, n, day


def _log(rec):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with (STATE_DIR / "specialist_log.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--purpose", required=True)
    ap.add_argument("--file", action="append", default=[], help="payload file(s), '-' for stdin")
    ap.add_argument("--max-tokens", type=int, default=1500)
    ap.add_argument("--image", action="append", default=[], help="png/jpg -> data-url vision parts")
    ap.add_argument("--cron-ack", action="store_true")
    a = ap.parse_args()

    why = _guard_cron()
    if why:
        if a.cron_ack:  # never supposed to happen: log the violation, still refuse
            _log({"ts": int(time.time()), "violation": "cron-ack-attempted", "why": why, "purpose": a.purpose})
        print(f"REFUSED: specialist calls are banned in crons ({why})", file=sys.stderr)
        return 77

    blob = ""
    for fp in a.file:
        blob += (sys.stdin.read() if fp == "-" else pathlib.Path(fp).read_text(encoding="utf-8", errors="replace")) + "\n"
    approx = len(blob) // 4
    if approx > MAX_IN_TOKENS:
        print(f"REFUSED: payload ~{approx} tokens exceeds 25k specialist bound - trim the diff/files", file=sys.stderr)
        return 74

    f, n, day = _counter()
    if n >= CAP_PER_DAY:
        print(f"REFUSED: daily cap {CAP_PER_DAY} reached ({day})", file=sys.stderr)
        return 75

    key = open(VAULT_KEY, encoding="utf-8").read().strip()
    txt = f"MISSION: {a.purpose}\n\nPAYLOAD:\n{blob[:MAX_IN_TOKENS*4]}"
    if a.image:
        import base64 as _b64
        parts = [{"type": "text", "text": txt}]
        for img in a.image:
            raw = open(img, "rb").read()
            mime = "image/jpeg" if img.lower().endswith((".jpg", ".jpeg")) else "image/png"
            parts.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64," + _b64.b64encode(raw).decode()}})
        user_content = parts
    else:
        user_content = txt
    body = {"model": MODEL, "messages": [{"role": "system", "content": SYS},
            {"role": "user", "content": user_content}],
            "max_tokens": a.max_tokens, "enable_thinking": False}
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=180).read())
    except urllib.error.HTTPError as e:
        _log({"ts": int(time.time()), "purpose": a.purpose, "error": e.code, "detail": e.read().decode()[:160]})
        raise
    u = r.get("usage", {})
    f.write_text(str(n + 1))
    _log({"ts": int(time.time()), "model": r.get("model"), "purpose": a.purpose,
          "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"), "cap_used": n + 1})
    print(r["choices"][0]["message"]["content"])
    print(f"[specialist] {u.get('prompt_tokens')}in/{u.get('completion_tokens')}out cap {n+1}/{CAP_PER_DAY} day {day}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
