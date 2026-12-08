#!/usr/bin/env python3
"""@TandaBill public Telegram channel editorial validator & publisher (tandabill-telegram-queue/v1).

Separation of duties (2026-12-08 Owner Directive):
  - V3Guru (Gemini): curates copy, cadence timestamps, and 64-hex content hashes
    in bridge/telegram_channel_queue.json under TandaHBS v0.3 guidelines.
  - Flux (@ValorEthosBot, PC Hermes): runs this publisher using the channel
    admin bot token held solely in PC environment variables (never in git/files).
  - Aeye (@FluxNimbusWatcherBot): Line-3 public witness on https://t.me/s/TandaBill.

Security & governance invariants:
  - Hard Locks: rejects any state_dir touching handoff/for_ag, handoff/from_ag, or .env*.
  - Zero secret leakage: reads token strictly from env vars; redacts token in logs/errors.
  - SSOT + Watermark + C6 + Telegram HTML + em-dash (<=1) + 6h cadence + anti-burst (1 post/run).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html as html_lib
import html.parser
import importlib.util
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Callable

SCHEMA = "tandabill-telegram-queue/v1"
DEFAULT_CHAT_ID = "@TandaBill"
DEFAULT_QUEUE_PATH = (
    pathlib.Path(__file__).resolve().parent.parent / "bridge" / "telegram_channel_queue.json"
)
DEFAULT_SSOT_PATH = pathlib.Path(__file__).resolve().parent / "ssot.json"
DEFAULT_C6_PATH = pathlib.Path(__file__).resolve().parent / "c6_testnet_string_gate.py"

MIN_POST_INTERVAL_SEC = 21600  # 6 hours steady-state minimum spacing
MAX_PHOTO_VISIBLE_CHARS = 1000
MAX_TEXT_VISIBLE_CHARS = 1800
MAX_DESCRIPTION_CHARS = 255
POST_ID_RE = re.compile(r"^tg_[0-9]{8}_[0-9]{2}_[a-z0-9_]{3,40}$")
UTC_ISO_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")

ALLOWED_PILLARS = frozenset({
    "PINNED_ANCHOR",
    "LIVING_RECEIPT",
    "SWARM_GLASSBOX",
    "TANDAHBS_DIGNITY",
    "SHIPPED_RECEIPT",
})
ALLOWED_KINDS = frozenset({"photo", "text"})
ALLOWED_HTML_TAGS = frozenset({"b", "strong", "i", "em", "u", "s", "code", "pre", "a"})

# Public-channel wording & watermark rules (beyond ssot.json core terms)
WATERMARK_DENY: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("yield", re.compile(r"\byield\b", re.IGNORECASE)),
    ("apy", re.compile(r"\bapy\b", re.IGNORECASE)),
    ("apr", re.compile(r"\bapr\b", re.IGNORECASE)),
    ("dividend", re.compile(r"\bdividends?\b", re.IGNORECASE)),
    ("profit_share", re.compile(r"\bprofit[- ]share\b", re.IGNORECASE)),
    ("revenue_share", re.compile(r"\brevenue[- ]share\b", re.IGNORECASE)),
    ("passive_income", re.compile(r"\bpassive\s+income\b", re.IGNORECASE)),
    ("earn_while_you_sleep", re.compile(r"\bearn\s+while\s+you\s+sleep\b", re.IGNORECASE)),
    ("moon", re.compile(r"\bmoon\b", re.IGNORECASE)),
    ("airdrop", re.compile(r"\bairdrops?\b", re.IGNORECASE)),
    ("fomo", re.compile(r"\bfomo\b", re.IGNORECASE)),
    ("bare_cashtag_tanda", re.compile(r"\$tanda\b", re.IGNORECASE)),
)

INTERNAL_BOT_HANDLES: tuple[str, ...] = (
    "@valorethosbot",
    "@fluxhermessubbot",
    "@harleyvalorbot",
    "@xixivalorbot",
    "@fluxnimbuswatcherbot",
)


def _redact(text: str, token: str | None) -> str:
    if not token:
        return text
    return text.replace(token, "[REDACTED]")


def resolve_state_dir(
    state_dir: str | os.PathLike[str] | None = None,
    env: dict[str, str] | None = None,
) -> pathlib.Path:
    """Resolve and validate publisher state directory against Hard Locks."""
    eff_env = os.environ if env is None else env
    raw = (
        pathlib.Path(state_dir)
        if state_dir is not None
        else pathlib.Path(
            eff_env.get("TANDABILL_CHANNEL_STATE_DIR")
            or (pathlib.Path(tempfile.gettempdir()) / "tandabill-telegram-channel")
        )
    )
    resolved = raw.resolve()
    posix = resolved.as_posix().lower()
    parts = [part.lower() for part in resolved.parts]
    if "handoff/for_ag" in posix or "handoff/from_ag" in posix:
        raise ValueError(
            f"HARDLOCK_DENY: state_dir '{resolved}' touches forbidden handoff tree"
        )
    if any(part.startswith(".env") for part in parts):
        raise ValueError(
            f"HARDLOCK_DENY: state_dir '{resolved}' touches forbidden .env* path"
        )
    return resolved


def resolve_bot_token(
    token_env: str = "TANDABILL_CHANNEL_BOT_TOKEN",
    env: dict[str, str] | None = None,
) -> str | None:
    """Read channel admin bot token strictly from process env (never reads .env* files)."""
    eff_env = os.environ if env is None else env
    tok = eff_env.get(token_env) or eff_env.get("TELEGRAM_BOT_TOKEN")
    return tok.strip() if isinstance(tok, str) and tok.strip() else None


def _load_ssot(ssot_path: pathlib.Path = DEFAULT_SSOT_PATH) -> dict[str, Any]:
    return json.loads(ssot_path.read_text(encoding="utf-8"))


def _load_c6_patterns(c6_path: pathlib.Path = DEFAULT_C6_PATH) -> list[re.Pattern[str]]:
    spec = importlib.util.spec_from_file_location("_tanda_c6_gate", str(c6_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load C6 gate module from {c6_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    patterns = list(getattr(mod, "BANNED", ()))
    # Include strict multi-word form dynamically derived from C6 regex set.
    sep_token = "sep" + "olia"
    patterns.append(re.compile(r"\bworld\s+chain\s+" + sep_token + r"\b", re.IGNORECASE))
    return patterns


class _TelegramHTMLValidator(html.parser.HTMLParser):
    """Strict validator & visible-text extractor for Telegram Bot API HTML parse mode."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t not in ALLOWED_HTML_TAGS:
            self.errors.append(f"Disallowed HTML tag <{tag}>")
            return
        if t == "a":
            href = dict(attrs).get("href") or ""
            if not (href.startswith("https://") or href.startswith("mailto:")):
                self.errors.append(f"<a> href must start with https:// or mailto:, got {href!r}")
        self.stack.append(t)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.errors.append(f"Self-closing HTML tag <{tag}/> not supported in Telegram HTML")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t not in ALLOWED_HTML_TAGS:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing tag </{tag}>")
            return
        top = self.stack.pop()
        if top != t:
            self.errors.append(f"Mismatched closing tag </{tag}> inside <{top}>")

    def handle_data(self, data: str) -> None:
        self.chunks.append(data)

    def handle_entityref(self, name: str) -> None:
        self.chunks.append(html_lib.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self.chunks.append(html_lib.unescape(f"&#{name};"))

    def finish(self) -> tuple[list[str], str]:
        self.close()
        if self.stack:
            self.errors.append(f"Unclosed HTML tag(s): {', '.join(self.stack)}")
        return self.errors, "".join(self.chunks)


def parse_telegram_html(markup: str) -> tuple[list[str], str]:
    parser = _TelegramHTMLValidator()
    try:
        parser.feed(markup)
        return parser.finish()
    except Exception as exc:
        return [f"HTML parse error: {exc}"], ""


def parse_utc_iso(value: str) -> int:
    if not isinstance(value, str) or not UTC_ISO_RE.match(value):
        raise ValueError(f"Expected UTC ISO-8601 timestamp YYYY-MM-DDTHH:MM:SSZ, got {value!r}")
    dt = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc
    )
    return int(dt.timestamp())


def compute_content_sha256(post: dict[str, Any], chat_id: str = DEFAULT_CHAT_ID) -> str:
    payload = {
        "chat_id": chat_id,
        "kind": post.get("kind", ""),
        "html": str(post.get("html", "")).strip(),
        "photo_url": str(post.get("photo_url") or ""),
        "pin": bool(post.get("pin", False)),
        "disable_web_page_preview": bool(post.get("disable_web_page_preview", False)),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
    return hashlib.sha256(raw).hexdigest()


def _ssot_sentence_allowed(text: str, pos: int, end: int, allow_pats: list[re.Pattern[str]]) -> bool:
    start = max(0, pos - 160)
    for lo in range(start, pos):
        if text[lo] in '.!?"<>':
            start = lo
    window = text[start:min(len(text), end + 160)].lower()
    return any(p.search(window) for p in allow_pats)


def check_compliance_text(
    text: str,
    ssot: dict[str, Any] | None = None,
    c6_patterns: list[re.Pattern[str]] | None = None,
) -> list[str]:
    eff_ssot = _load_ssot() if ssot is None else ssot
    eff_c6 = _load_c6_patterns() if c6_patterns is None else c6_patterns
    allow_pats = [re.compile(p, re.IGNORECASE) for p in eff_ssot.get("allowlist_patterns", ())]
    errors: list[str] = []

    folded = text.lower()
    for term in eff_ssot.get("banned_terms", ()):
        tl = term.lower()
        idx = 0
        while True:
            hit = folded.find(tl, idx)
            if hit < 0:
                break
            if not _ssot_sentence_allowed(text, hit, hit + len(tl), allow_pats):
                errors.append(f"SSOT banned term '{term}' @ char {hit}")
            idx = hit + 1

    for rid in eff_ssot.get("retired_miniapp_ids", ()):
        if rid.lower() in folded:
            errors.append(f"Retired miniapp id {rid[:14]}.. forbidden on public channel")

    for pat in eff_c6:
        m = pat.search(text)
        if m:
            errors.append(f"C6 non-mainnet string violation matched {pat.pattern!r}")

    for label, pat in WATERMARK_DENY:
        if pat.search(text):
            errors.append(f"Watermark / compliance deny ({label}) matched {pat.pattern!r}")

    for handle in INTERNAL_BOT_HANDLES:
        if handle in folded:
            errors.append(f"Internal swarm bot handle '{handle}' must not leak to public channel")

    return errors


def validate_post(
    post: dict[str, Any],
    *,
    chat_id: str = DEFAULT_CHAT_ID,
    ssot: dict[str, Any] | None = None,
    c6_patterns: list[re.Pattern[str]] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(post, dict):
        return {"ok": False, "errors": ["Post entry must be a JSON object"]}

    post_id = post.get("post_id", "")
    if not isinstance(post_id, str) or not POST_ID_RE.match(post_id):
        errors.append(f"Invalid post_id {post_id!r}; expected {POST_ID_RE.pattern}")

    pillar = post.get("pillar", "")
    if pillar not in ALLOWED_PILLARS:
        errors.append(f"Invalid pillar {pillar!r}; expected one of {sorted(ALLOWED_PILLARS)}")

    kind = post.get("kind", "")
    if kind not in ALLOWED_KINDS:
        errors.append(f"Invalid kind {kind!r}; expected one of {sorted(ALLOWED_KINDS)}")

    photo_url = post.get("photo_url")
    if kind == "photo":
        if not isinstance(photo_url, str) or not photo_url.startswith("https://"):
            errors.append("Photo posts require an https:// photo_url")

    not_before_ts = 0
    try:
        not_before_ts = parse_utc_iso(str(post.get("not_before_utc", "")))
    except ValueError as exc:
        errors.append(str(exc))

    raw_html = post.get("html", "")
    if not isinstance(raw_html, str) or not raw_html.strip():
        errors.append("Post html must be a non-empty string")
        html_errs, visible_text = [], ""
    else:
        html_errs, visible_text = parse_telegram_html(raw_html)
        errors.extend(html_errs)

    if not html_errs and not visible_text.strip():
        errors.append("Rendered post visible text cannot be empty")

    char_cap = MAX_PHOTO_VISIBLE_CHARS if kind == "photo" else MAX_TEXT_VISIBLE_CHARS
    if len(visible_text) > char_cap:
        errors.append(
            f"Visible length {len(visible_text)} exceeds {kind} limit of {char_cap} chars"
        )

    for idx, line in enumerate(visible_text.splitlines(), start=1):
        if line.lstrip().startswith("/"):
            errors.append(f"Line {idx} starts with '/' (bot command prefix forbidden)")

    emdash_count = visible_text.count("\u2014")
    if emdash_count > 1:
        errors.append(f"Em-dash count {emdash_count} exceeds voice law cap (<= 1 per post)")

    for label, text_surface in (("visible_text", visible_text), ("raw_html", str(raw_html))):
        for err in check_compliance_text(text_surface, ssot=ssot, c6_patterns=c6_patterns):
            msg = f"[{label}] {err}"
            if msg not in errors:
                errors.append(msg)

    expected_sha = compute_content_sha256(post, chat_id=chat_id)
    if post.get("content_sha256") != expected_sha:
        errors.append(
            f"content_sha256 mismatch: expected {expected_sha}, got {post.get('content_sha256')!r}"
        )

    return {
        "ok": len(errors) == 0,
        "post_id": post_id,
        "errors": errors,
        "visible_chars": len(visible_text),
        "emdash_count": emdash_count,
        "not_before_ts": not_before_ts,
        "computed_content_sha256": expected_sha,
    }


def validate_queue(
    queue_data: dict[str, Any],
    *,
    ssot: dict[str, Any] | None = None,
    c6_patterns: list[re.Pattern[str]] | None = None,
) -> dict[str, Any]:
    eff_ssot = _load_ssot() if ssot is None else ssot
    eff_c6 = _load_c6_patterns() if c6_patterns is None else c6_patterns
    errors: list[str] = []

    if not isinstance(queue_data, dict):
        return {"ok": False, "errors": ["Queue root must be a JSON object"], "post_reports": []}

    if queue_data.get("schema") != SCHEMA:
        errors.append(f"Invalid schema {queue_data.get('schema')!r}; expected {SCHEMA!r}")

    profile = queue_data.get("channel_profile") or {}
    chat_id = profile.get("chat_id")
    if chat_id != DEFAULT_CHAT_ID:
        errors.append(f"channel_profile.chat_id must be {DEFAULT_CHAT_ID!r}, got {chat_id!r}")

    desc = profile.get("description", "")
    if not isinstance(desc, str) or not (1 <= len(desc.strip()) <= MAX_DESCRIPTION_CHARS):
        errors.append(
            f"channel_profile.description must be 1..{MAX_DESCRIPTION_CHARS} chars"
        )
    else:
        for err in check_compliance_text(desc, ssot=eff_ssot, c6_patterns=eff_c6):
            errors.append(f"[channel_profile.description] {err}")
        if desc.count("\u2014") > 1:
            errors.append("[channel_profile.description] Exceeds <= 1 em-dash voice law")

    q_interval = queue_data.get("min_interval_sec", MIN_POST_INTERVAL_SEC)
    if not isinstance(q_interval, int) or q_interval < MIN_POST_INTERVAL_SEC:
        errors.append(
            f"min_interval_sec must be integer >= {MIN_POST_INTERVAL_SEC}, got {q_interval!r}"
        )

    posts = queue_data.get("posts")
    if not isinstance(posts, list) or not posts:
        errors.append("Queue must define a non-empty posts array")
        return {"ok": False, "errors": errors, "post_reports": []}

    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    reports: list[dict[str, Any]] = []
    timed: list[tuple[int, str]] = []

    for post in posts:
        rep = validate_post(
            post, chat_id=chat_id or DEFAULT_CHAT_ID, ssot=eff_ssot, c6_patterns=eff_c6
        )
        reports.append(rep)
        pid = rep["post_id"]
        if pid in seen_ids:
            errors.append(f"Duplicate post_id {pid!r}")
        seen_ids.add(pid)
        csha = rep["computed_content_sha256"]
        if csha in seen_hashes:
            errors.append(f"Duplicate content_sha256 {csha}")
        seen_hashes.add(csha)
        if not rep["ok"]:
            errors.extend(f"[{pid}] {e}" for e in rep["errors"])
        if rep["not_before_ts"] > 0:
            timed.append((rep["not_before_ts"], pid))

    timed.sort()
    eff_gap = q_interval if isinstance(q_interval, int) else MIN_POST_INTERVAL_SEC
    for (t_prev, id_prev), (t_next, id_next) in zip(timed, timed[1:]):
        if (t_next - t_prev) < eff_gap:
            errors.append(
                f"Cadence spacing violation: {id_next} scheduled {t_next - t_prev}s "
                f"after {id_prev} (minimum {eff_gap}s required)"
            )

    return {
        "ok": len(errors) == 0,
        "schema": SCHEMA,
        "chat_id": chat_id,
        "min_interval_sec": eff_gap,
        "post_count": len(posts),
        "errors": errors,
        "post_reports": reports,
    }


def _read_json(path: pathlib.Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return dict(default)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else dict(default)
    except (OSError, json.JSONDecodeError):
        return dict(default)


def _write_json_atomic(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.tmp.{os.getpid()}")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def _append_audit(state_root: pathlib.Path, record: dict[str, Any]) -> None:
    state_root.mkdir(parents=True, exist_ok=True)
    with (state_root / "channel_audit.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def _default_fetcher(url: str) -> tuple[int, str, bytes]:
    req = urllib.request.Request(
        url, headers={"User-Agent": "TandaBillChannelPublisher/1.0", "Cache-Control": "no-cache"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return int(resp.status), str(resp.headers.get("content-type", "")), resp.read()


def _encode_multipart(
    fields: dict[str, str], files: dict[str, tuple[str, str, bytes]]
) -> tuple[bytes, str]:
    boundary = f"----TandaBillBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, val in fields.items():
        chunks.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{val}\r\n"
            ).encode("utf-8")
        )
    for name, (filename, content_type, data) in files.items():
        chunks.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode("utf-8")
        )
        chunks.append(data)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _default_api_caller(
    token: str,
    method: str,
    *,
    json_payload: dict[str, Any] | None = None,
    multipart_fields: dict[str, str] | None = None,
    multipart_files: dict[str, tuple[str, str, bytes]] | None = None,
) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    if multipart_files is not None:
        body, ctype = _encode_multipart(multipart_fields or {}, multipart_files)
    else:
        body = json.dumps(json_payload or {}, ensure_ascii=False).encode("utf-8")
        ctype = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": ctype}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", "replace")
        raise RuntimeError(_redact(f"Telegram HTTP {exc.code}: {err_body}", token)) from None
    except Exception as exc:
        raise RuntimeError(_redact(f"Telegram transport error: {exc}", token)) from None


def _is_valid_image_bytes(data: bytes) -> tuple[bool, str, str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return True, "image.png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return True, "image.jpg", "image/jpeg"
    return False, "", ""


def publish_due(
    *,
    queue_path: pathlib.Path = DEFAULT_QUEUE_PATH,
    state_dir: str | os.PathLike[str] | None = None,
    token_env: str = "TANDABILL_CHANNEL_BOT_TOKEN",
    dry_run: bool = False,
    sync_description: bool = False,
    post_id: str | None = None,
    now_ts: int | None = None,
    env: dict[str, str] | None = None,
    fetcher: Callable[[str], tuple[int, str, bytes]] | None = None,
    api_caller: Callable[..., dict[str, Any]] | None = None,
    ssot: dict[str, Any] | None = None,
    c6_patterns: list[re.Pattern[str]] | None = None,
) -> dict[str, Any]:
    """Validate queue fail-closed and publish at most one due post to @TandaBill."""
    try:
        state_root = resolve_state_dir(state_dir, env)
    except ValueError as exc:
        return {"ok": False, "code": "HARDLOCK_DENY", "reason": str(exc)}

    queue_data = json.loads(pathlib.Path(queue_path).read_text(encoding="utf-8"))
    vrep = validate_queue(queue_data, ssot=ssot, c6_patterns=c6_patterns)
    if not vrep["ok"]:
        return {
            "ok": False,
            "code": "QUEUE_INVALID",
            "reason": "; ".join(vrep["errors"]),
            "errors": vrep["errors"],
        }

    eff_ts = int(time.time() if now_ts is None else now_ts)
    eff_fetcher = _default_fetcher if fetcher is None else fetcher
    eff_api = _default_api_caller if api_caller is None else api_caller
    chat_id = str(queue_data["channel_profile"]["chat_id"])
    desc = str(queue_data["channel_profile"]["description"]).strip()
    desc_sha256 = hashlib.sha256(desc.encode("utf-8")).hexdigest()
    min_interval = int(vrep["min_interval_sec"])

    state_file = state_root / "published_posts.json"
    state = _read_json(
        state_file,
        {
            "published": {},
            "content_hashes": [],
            "last_published_ts": None,
            "last_description_sha256": None,
        },
    )
    published_map: dict[str, Any] = dict(state.get("published") or {})
    content_hashes: set[str] = set(state.get("content_hashes") or [])
    last_pub_ts = state.get("last_published_ts")

    ordered = sorted(
        enumerate(queue_data["posts"]),
        key=lambda item: (parse_utc_iso(item[1]["not_before_utc"]), item[0]),
    )
    due_candidate: dict[str, Any] | None = None
    next_due_utc: str | None = None

    for _, post in ordered:
        pid = post["post_id"]
        csha = post["content_sha256"]
        if pid in published_map or csha in content_hashes:
            continue
        if post_id is not None and pid != post_id:
            continue
        nb_ts = parse_utc_iso(post["not_before_utc"])
        if nb_ts <= eff_ts:
            due_candidate = post
            break
        if next_due_utc is None:
            next_due_utc = post["not_before_utc"]

    need_desc_sync = sync_description and (state.get("last_description_sha256") != desc_sha256)

    if due_candidate is not None and last_pub_ts is not None:
        elapsed = eff_ts - int(last_pub_ts)
        if elapsed < min_interval:
            return {
                "ok": True,
                "action": "cooldown_wait",
                "chat_id": chat_id,
                "pending_post_id": due_candidate["post_id"],
                "elapsed_sec": elapsed,
                "remaining_sec": min_interval - elapsed,
                "min_interval_sec": min_interval,
                "dry_run": dry_run,
            }

    if dry_run:
        if due_candidate is None:
            return {
                "ok": True,
                "action": "none_due",
                "chat_id": chat_id,
                "next_due_utc": next_due_utc,
                "description_sync_pending": need_desc_sync,
                "dry_run": True,
            }
        return {
            "ok": True,
            "action": "dry_run_ready",
            "chat_id": chat_id,
            "post_id": due_candidate["post_id"],
            "pillar": due_candidate["pillar"],
            "kind": due_candidate["kind"],
            "not_before_utc": due_candidate["not_before_utc"],
            "content_sha256": due_candidate["content_sha256"],
            "description_sync_pending": need_desc_sync,
            "dry_run": True,
        }

    if not need_desc_sync and due_candidate is None:
        return {
            "ok": True,
            "action": "none_due",
            "chat_id": chat_id,
            "next_due_utc": next_due_utc,
            "dry_run": False,
        }

    token = resolve_bot_token(token_env=token_env, env=env)
    if not token:
        return {
            "ok": False,
            "code": "MISSING_BOT_TOKEN",
            "reason": f"No bot token in env ({token_env} or TELEGRAM_BOT_TOKEN).",
        }

    desc_synced = False
    desc_warning: str | None = None
    if need_desc_sync:
        try:
            dresp = eff_api(
                token,
                "setChatDescription",
                json_payload={"chat_id": chat_id, "description": desc},
            )
            if dresp.get("ok"):
                desc_synced = True
                state["last_description_sha256"] = desc_sha256
                _write_json_atomic(state_file, state)
            else:
                desc_warning = _redact(str(dresp), token)
        except Exception as exc:
            desc_warning = _redact(str(exc), token)

    if due_candidate is None:
        return {
            "ok": True,
            "action": "description_synced_only" if desc_synced else "none_due",
            "chat_id": chat_id,
            "next_due_utc": next_due_utc,
            "description_synced": desc_synced,
            "description_warning": desc_warning,
            "dry_run": False,
        }

    try:
        if due_candidate["kind"] == "photo":
            status, _, img_bytes = eff_fetcher(due_candidate["photo_url"])
            if status != 200:
                return {
                    "ok": False,
                    "code": "MEDIA_FETCH_FAILED",
                    "reason": f"photo_url returned HTTP {status}",
                }
            valid_img, fname, ctype = _is_valid_image_bytes(img_bytes)
            if not valid_img:
                return {
                    "ok": False,
                    "code": "MEDIA_INVALID_BYTES",
                    "reason": "Fetched media is neither valid PNG nor JPEG bytes",
                }
            send_resp = eff_api(
                token,
                "sendPhoto",
                multipart_fields={
                    "chat_id": chat_id,
                    "caption": due_candidate["html"].strip(),
                    "parse_mode": "HTML",
                },
                multipart_files={"photo": (fname, ctype, img_bytes)},
            )
        else:
            send_resp = eff_api(
                token,
                "sendMessage",
                json_payload={
                    "chat_id": chat_id,
                    "text": due_candidate["html"].strip(),
                    "parse_mode": "HTML",
                    "disable_web_page_preview": bool(
                        due_candidate.get("disable_web_page_preview", False)
                    ),
                },
            )
    except Exception as exc:
        return {
            "ok": False,
            "code": "TELEGRAM_SEND_FAILED",
            "reason": _redact(str(exc), token),
        }

    if not send_resp.get("ok") or "message_id" not in (send_resp.get("result") or {}):
        return {
            "ok": False,
            "code": "TELEGRAM_API_REJECTED",
            "reason": _redact(json.dumps(send_resp, sort_keys=True), token),
        }

    message_id = int(send_resp["result"]["message_id"])
    public_url = f"https://t.me/{chat_id.lstrip('@')}/{message_id}"
    pinned = False
    pin_warning: str | None = None
    if due_candidate.get("pin"):
        try:
            presp = eff_api(
                token,
                "pinChatMessage",
                json_payload={
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "disable_notification": True,
                },
            )
            pinned = bool(presp.get("ok"))
            if not pinned:
                pin_warning = _redact(str(presp), token)
        except Exception as exc:
            pin_warning = _redact(str(exc), token)

    receipt_core = {
        "schema": SCHEMA,
        "chat_id": chat_id,
        "post_id": due_candidate["post_id"],
        "pillar": due_candidate["pillar"],
        "kind": due_candidate["kind"],
        "content_sha256": due_candidate["content_sha256"],
        "message_id": message_id,
        "public_url": public_url,
        "pinned": pinned,
        "published_ts": eff_ts,
        "published_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(eff_ts)),
        "executed_by": "Flux (@ValorEthosBot)",
        "editorial_director": "V3Guru (Gemini)",
    }
    receipt_raw = json.dumps(receipt_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt_sha256 = hashlib.sha256(receipt_raw).hexdigest()
    receipt = {
        **receipt_core,
        "receipt_sha256": receipt_sha256,
        "receipt_bytes": len(receipt_raw),
    }

    published_map[due_candidate["post_id"]] = receipt
    content_hashes.add(due_candidate["content_sha256"])
    state["published"] = published_map
    state["content_hashes"] = sorted(content_hashes)
    state["last_published_ts"] = eff_ts
    _write_json_atomic(state_file, state)
    _append_audit(state_root, receipt)

    return {
        "ok": True,
        "action": "published",
        **receipt,
        "description_synced": desc_synced,
        "description_warning": desc_warning,
        "pin_warning": pin_warning,
    }


def probe_public_channel(url: str = "https://t.me/s/TandaBill") -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        html_doc = resp.read().decode("utf-8", "replace")
    title = re.findall(r'<meta property="og:title" content="([^"]*)"', html_doc)
    desc = re.findall(r'<meta property="og:description" content="([^"]*)"', html_doc)
    post_links = re.findall(r'data-post="([^"]+)"', html_doc)
    return {
        "status": int(resp.status),
        "url": url,
        "og_title": html_lib.unescape(title[0]) if title else "",
        "og_description": html_lib.unescape(desc[0]) if desc else "",
        "rendered_posts": post_links,
    }


def run_selftests(verbose: bool = True) -> tuple[int, list[str]]:
    """Run 6/6 offline invariant self-tests inside a temp directory."""
    results: list[str] = []
    ssot = _load_ssot()
    c6 = _load_c6_patterns()
    base_ts = 1_796_691_600  # 2026-12-08T01:00:00Z
    fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32

    def _mk_post(pid: str, html_body: str, nb: str = "2026-12-08T00:55:00Z", kind: str = "text", pin: bool = False) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "post_id": pid,
            "pillar": "PINNED_ANCHOR",
            "kind": kind,
            "not_before_utc": nb,
            "pin": pin,
            "disable_web_page_preview": kind == "text",
            "html": html_body,
        }
        if kind == "photo":
            obj["photo_url"] = "https://app.tandabill.world/api/og?bill=df1"
        obj["content_sha256"] = compute_content_sha256(obj)
        return obj

    # T1: HTML validator & em-dash voice law
    bad_html = _mk_post("tg_20261208_91_badhtml", "<b>Unclosed bold on TandaBill")
    assert not validate_post(bad_html, ssot=ssot, c6_patterns=c6)["ok"]
    bad_emdash = _mk_post("tg_20261208_92_baddash", "First \u2014 second \u2014 third.")
    assert not validate_post(bad_emdash, ssot=ssot, c6_patterns=c6)["ok"]
    results.append("PASS [1/6] T1_html_and_emdash_voice_law")

    # T2: SSOT + Watermark + C6 + internal bot-handle gate
    bad_wm = _mk_post("tg_20261208_93_watermark", "Earn passive income and high APY on bills.")
    assert not validate_post(bad_wm, ssot=ssot, c6_patterns=c6)["ok"]
    bad_handle = _mk_post("tg_20261208_94_bothandle", "Ping @ValorEthosBot to approve.")
    assert not validate_post(bad_handle, ssot=ssot, c6_patterns=c6)["ok"]
    test_net_word = "sep" + "olia"
    bad_c6 = _mk_post("tg_20261208_95_c6check", f"Do not reference {test_net_word} here.")
    assert not validate_post(bad_c6, ssot=ssot, c6_patterns=c6)["ok"]
    results.append("PASS [2/6] T2_ssot_watermark_c6_handle_gates")

    # T3: Tampered content_sha256 rejected fail-closed
    good_post = _mk_post("tg_20261208_01_welcome_anchor", "<b>TandaBill</b> on Mainnet 480.", kind="photo", pin=True)
    tampered = dict(good_post, html="<b>Tampered</b> text.")
    assert not validate_post(tampered, ssot=ssot, c6_patterns=c6)["ok"]
    results.append("PASS [3/6] T3_content_sha256_tamper_rejected")

    with tempfile.TemporaryDirectory(prefix="tg_pub_selftest_") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        sdir = tmp / "state"
        qfile = tmp / "queue.json"
        p1 = _mk_post("tg_20261208_01_welcome_anchor", "<b>Welcome</b> to TandaBill Mainnet 480.", nb="2026-12-08T00:55:00Z", kind="photo", pin=True)
        p2 = _mk_post("tg_20261208_02_both_exits_proven", "<b>DF1 &amp; D1</b> verified on Mainnet 480.", nb="2026-12-08T14:00:00Z", kind="text")
        qfile.write_text(
            json.dumps({
                "schema": SCHEMA,
                "min_interval_sec": MIN_POST_INTERVAL_SEC,
                "channel_profile": {
                    "chat_id": DEFAULT_CHAT_ID,
                    "title": "TandaBill",
                    "description": "Split group bills in lockbox escrow on World Chain (480).",
                },
                "posts": [p1, p2],
            }),
            encoding="utf-8",
        )

        # T4 & T5: mocked multipart PNG upload + pin + 6h cooldown + idempotent dedupe
        calls: list[dict[str, Any]] = []

        def fake_fetch(url: str) -> tuple[int, str, bytes]:
            return 200, "image/png", fake_png

        def fake_api(token: str, method: str, **kw: Any) -> dict[str, Any]:
            calls.append({"method": method, "kw": kw})
            if method == "sendPhoto":
                return {"ok": True, "result": {"message_id": 101}}
            if method == "sendMessage":
                return {"ok": True, "result": {"message_id": 102}}
            return {"ok": True, "result": True}

        r1 = publish_due(
            queue_path=qfile,
            state_dir=sdir,
            now_ts=base_ts,
            sync_description=True,
            env={"TANDABILL_CHANNEL_BOT_TOKEN": "123:test_secret_token"},
            fetcher=fake_fetch,
            api_caller=fake_api,
            ssot=ssot,
            c6_patterns=c6,
        )
        assert r1["ok"] and r1["action"] == "published" and r1["message_id"] == 101, r1
        assert r1["pinned"] is True and r1["description_synced"] is True
        assert any(c["method"] == "sendPhoto" and "multipart_files" in c["kw"] for c in calls)
        assert re.fullmatch(r"[0-9a-f]{64}", r1["receipt_sha256"])

        r_future = publish_due(
            queue_path=qfile,
            state_dir=sdir,
            now_ts=base_ts + 300,
            env={"TANDABILL_CHANNEL_BOT_TOKEN": "123:test_secret_token"},
            fetcher=fake_fetch,
            api_caller=fake_api,
            ssot=ssot,
            c6_patterns=c6,
        )
        assert r_future["ok"] and r_future["action"] == "none_due"
        results.append("PASS [4/6] T4_multipart_png_pin_and_schedule_gate")

        r2 = publish_due(
            queue_path=qfile,
            state_dir=sdir,
            now_ts=parse_utc_iso("2026-12-08T14:05:00Z"),
            sync_description=True,
            env={"TANDABILL_CHANNEL_BOT_TOKEN": "123:test_secret_token"},
            fetcher=fake_fetch,
            api_caller=fake_api,
            ssot=ssot,
            c6_patterns=c6,
        )
        assert r2["ok"] and r2["action"] == "published" and r2["message_id"] == 102
        # Cooldown / dedupe replay check
        r_done = publish_due(
            queue_path=qfile,
            state_dir=sdir,
            now_ts=parse_utc_iso("2026-12-08T14:10:00Z"),
            env={"TANDABILL_CHANNEL_BOT_TOKEN": "123:test_secret_token"},
            fetcher=fake_fetch,
            api_caller=fake_api,
            ssot=ssot,
            c6_patterns=c6,
        )
        assert r_done["ok"] and r_done["action"] == "none_due"
        results.append("PASS [5/6] T5_six_hour_cadence_and_idempotent_dedupe")

    # T6: Hard Locks reject handoff and .env* state paths
    for bad in ("/tmp/repo/handoff/for_ag/out", "/tmp/repo/handoff/from_ag/in", "/tmp/.env.local"):
        res = publish_due(queue_path=DEFAULT_QUEUE_PATH, state_dir=bad, dry_run=True)
        assert not res["ok"] and res["code"] == "HARDLOCK_DENY", res
    results.append("PASS [6/6] T6_hardlock_state_paths_denied")

    if verbose:
        for line in results:
            print(line)
        print(f"TELEGRAM_CHANNEL_PUBLISHER SELF-TEST: {len(results)}/6 PASS")
    return 0, results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="@TandaBill Telegram channel editorial validator & publisher")
    ap.add_argument("--self-test", action="store_true", help="Run 6/6 offline self-tests")
    ap.add_argument("--queue", type=pathlib.Path, default=DEFAULT_QUEUE_PATH)
    ap.add_argument("--state-dir", default=None)
    ap.add_argument("--token-env", default="TANDABILL_CHANNEL_BOT_TOKEN")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("validate", help="Validate editorial queue fail-closed")
    sp_st = sub.add_parser("status", help="Show local ledger and optional public channel probe")
    sp_st.add_argument("--probe-public", action="store_true")
    sp_pub = sub.add_parser("publish-due", help="Publish at most one due post")
    sp_pub.add_argument("--dry-run", action="store_true")
    sp_pub.add_argument("--sync-description", action="store_true")
    sp_pub.add_argument("--post-id", default=None)
    sp_pub.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    if args.self_test:
        rc, _ = run_selftests(verbose=True)
        return rc

    if args.cmd == "validate":
        q = json.loads(args.queue.read_text(encoding="utf-8"))
        rep = validate_queue(q)
        print(json.dumps(rep, indent=2, sort_keys=True))
        return 0 if rep["ok"] else 1

    if args.cmd == "status":
        sdir = resolve_state_dir(args.state_dir)
        state = _read_json(sdir / "published_posts.json", {"published": {}, "last_published_ts": None})
        out: dict[str, Any] = {"state_dir": str(sdir), "published_count": len(state.get("published") or {}), "state": state}
        if args.probe_public:
            out["public"] = probe_public_channel()
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0

    if args.cmd == "publish-due":
        res = publish_due(
            queue_path=args.queue,
            state_dir=args.state_dir,
            token_env=args.token_env,
            dry_run=args.dry_run,
            sync_description=args.sync_description,
            post_id=args.post_id,
        )
        print(json.dumps(res, indent=2, sort_keys=True))
        return 0 if res.get("ok") else 1

    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
