#!/usr/bin/env python3
"""Additive dual-mode Swarm dispatcher (guru-dispatch/v1) with Telegram-First Law
and strict cost-disciplined cloud wake guards.

Hard rules enforced by this module:
  1. TELEGRAM_FIRST_LAW = True (immutable): curated @tagged Telegram prompt
     blocks remain the primary owner control surface. Any call attempting to
     mute or replace Telegram delivery fails closed.
  2. Telegram hygiene gates: < 3,500 chars, card t_<8hex>, no line may start
     with '@' or '/', and ONLY the assigned agent's @handle may appear in the
     block (unassigned/sleeping peers must be named in plain text).
  3. CLOUD_GUARD_DENY for costly cloud specialists (Nimbus, Harley, Qwen4Max):
     kept asleep on routine 6h waves and cron jobs, capped at <= 15 steps, and
     rate-limited per UTC day plus 24h spacing for rig_maintenance_24h.
  4. Hard Locks: never read/write under handoff/for_ag, handoff/from_ag, or .env*.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import time
from typing import Any

SCHEMA = "guru-dispatch/v1"
TELEGRAM_FIRST_LAW = True
CLOUD_GUARD_DENY = "CLOUD_GUARD_DENY"
TELEGRAM_HYGIENE_DENY = "TELEGRAM_HYGIENE_DENY"

MAX_TELEGRAM_CHARS = 3500
MAX_CLOUD_STEPS = 15
DAILY_CLOUD_WAKE_CAP = 1
QWEN4_MAX_DAILY_CAP = 5
FLEET_DAILY_CLOUD_CAP = 5
MAINTENANCE_COOLDOWN_SEC = 86400

SANCTIONED_CLOUD_REASONS = frozenset({
    "rig_maintenance_24h",
    "env_blocker",
    "security_gate",
    "deadlock_2strike",
})

AGENTS: dict[str, dict[str, Any]] = {
    "Flux": {
        "handle": "@ValorEthosBot",
        "tier": "local_daily",
        "daily_cap": None,
    },
    "Xixi": {
        "handle": "@XixiValorBot",
        "tier": "local_daily",
        "daily_cap": None,
    },
    "Aeye": {
        "handle": "@FluxNimbusWatcherBot",
        "tier": "local_daily",
        "daily_cap": None,
    },
    "Nimbus": {
        "handle": "@FluxHermesSubBot",
        "tier": "cloud_specialist",
        "daily_cap": DAILY_CLOUD_WAKE_CAP,
    },
    "Harley": {
        "handle": "@HarleyValorBot",
        "tier": "cloud_specialist",
        "daily_cap": DAILY_CLOUD_WAKE_CAP,
    },
    "Qwen4Max": {
        "handle": "scripts/specialist_call.py",
        "tier": "cloud_specialist",
        "daily_cap": QWEN4_MAX_DAILY_CAP,
    },
}

_CARD_RE = re.compile(r"^t_[0-9a-f]{8}$")
_TELEGRAM_HANDLES: dict[str, str] = {
    name: cfg["handle"]
    for name, cfg in AGENTS.items()
    if isinstance(cfg.get("handle"), str) and cfg["handle"].startswith("@")
}


def resolve_state_dir(
    state_dir: str | os.PathLike[str] | None = None,
    env: dict[str, str] | None = None,
) -> pathlib.Path:
    """Resolve and validate the dispatcher state directory against Hard Locks."""
    eff_env = os.environ if env is None else env
    raw = (
        pathlib.Path(state_dir)
        if state_dir is not None
        else pathlib.Path(
            eff_env.get("GURU_DISPATCH_STATE_DIR")
            or (pathlib.Path(tempfile.gettempdir()) / "tanda-guru-dispatch")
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


def validate_telegram_block(
    agent: str,
    card_id: str,
    telegram_block: str,
    *,
    mute_telegram: bool = False,
    replace_telegram: bool = False,
) -> tuple[bool, str, str]:
    """Validate Telegram-First Law and strict Telegram prompt hygiene."""
    if TELEGRAM_FIRST_LAW is not True or mute_telegram or replace_telegram:
        return (
            False,
            "TELEGRAM_FIRST_LAW_VIOLATION",
            "Telegram-First Law is immutable: cannot mute or replace Telegram delivery.",
        )
    if agent not in AGENTS:
        return (
            False,
            TELEGRAM_HYGIENE_DENY,
            f"Unknown agent '{agent}'; expected one of {', '.join(AGENTS)}.",
        )
    if not isinstance(card_id, str) or not _CARD_RE.match(card_id):
        return (
            False,
            TELEGRAM_HYGIENE_DENY,
            f"Invalid Swarm-Card '{card_id}'; expected ^t_[0-9a-f]{{8}}$.",
        )
    if not isinstance(telegram_block, str) or not telegram_block.strip():
        return (
            False,
            "TELEGRAM_FIRST_LAW_VIOLATION",
            "telegram_block must be a non-empty string.",
        )
    if len(telegram_block) >= MAX_TELEGRAM_CHARS:
        return (
            False,
            TELEGRAM_HYGIENE_DENY,
            f"telegram_block length {len(telegram_block)} exceeds <{MAX_TELEGRAM_CHARS} char cap.",
        )

    for idx, line in enumerate(telegram_block.splitlines(), start=1):
        if line.startswith(("@", "/")) or line.lstrip().startswith(("@", "/")):
            return (
                False,
                TELEGRAM_HYGIENE_DENY,
                f"Line {idx} starts with '@' or '/', violating Telegram hygiene law.",
            )

    expected_handle = _TELEGRAM_HANDLES.get(agent)
    if expected_handle and expected_handle not in telegram_block:
        return (
            False,
            TELEGRAM_HYGIENE_DENY,
            f"Assigned handle '{expected_handle}' missing from Telegram block for {agent}.",
        )

    for peer_name, peer_handle in _TELEGRAM_HANDLES.items():
        if peer_name != agent and peer_handle in telegram_block:
            return (
                False,
                TELEGRAM_HYGIENE_DENY,
                f"Unassigned peer handle '{peer_handle}' ({peer_name}) found inside {agent} block.",
            )

    return True, "TELEGRAM_HYGIENE_OK", "Telegram block validated."


def build_telegram_block(
    agent: str,
    card_id: str,
    title: str,
    tasks: list[str] | tuple[str, ...],
    *,
    max_steps: int | None = None,
    wake_reason: str | None = None,
    now_ts: int | None = None,
) -> str:
    """Render a clean Telegram prompt block obeying single-lane @tag isolation."""
    if agent not in AGENTS:
        raise ValueError(f"Unknown agent: {agent}")
    cfg = AGENTS[agent]
    handle = cfg["handle"]
    peers_plain = ", ".join(name for name in AGENTS if name != agent)
    ts = int(time.time() if now_ts is None else now_ts)
    utc_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))
    step_cap = max_steps if max_steps is not None else (
        MAX_CLOUD_STEPS if cfg["tier"] == "cloud_specialist" else 29
    )
    wake_clause = f", wake_reason={wake_reason}" if wake_reason else ""
    assign_label = (
        f"{handle} ({agent})" if str(handle).startswith("@") else f"{agent} via {handle}"
    )

    lines = [
        f"SWARM ORDER — V3Guru 6h Pulse ({card_id} / {title})",
        "",
        f"Assigned: {assign_label}. Peers {peers_plain} in plain text only.",
        (
            f"Pre-flight ({utc_iso}, max <={step_cap} steps{wake_clause}): "
            "run `git fetch origin --prune` before touching refs."
        ),
    ]
    for i, task in enumerate(tasks, start=1):
        clean_task = " ".join(str(task).splitlines()).strip()
        if clean_task.startswith(("@", "/")):
            clean_task = f"Task: {clean_task}"
        lines.append(f"{i}. {clean_task}")

    lines.extend([
        "",
        (
            f"Receipt trailers: Swarm-Card: {card_id} | Executed-By: {agent} "
            f"| Adjudicated-By: Flux | Receipt-SHA256: <64hex> + Bytes:<int>"
        ),
    ])
    return "\n".join(lines)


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
    with (state_root / "dispatch_audit.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def evaluate_cloud_guard(
    agent: str,
    *,
    wake_reason: str | None = None,
    max_steps: int | None = None,
    state_dir: str | os.PathLike[str] | None = None,
    now_ts: int | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Evaluate cost-tier wake gate and daily cap rules for an agent."""
    try:
        resolved_dir = resolve_state_dir(state_dir, env)
    except ValueError as exc:
        return {"ok": False, "code": "HARDLOCK_DENY", "reason": str(exc)}

    if agent not in AGENTS:
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": f"{CLOUD_GUARD_DENY}: unknown agent '{agent}'.",
            "state_dir": str(resolved_dir),
        }

    cfg = AGENTS[agent]
    ts = int(time.time() if now_ts is None else now_ts)
    utc_day = time.strftime("%Y-%m-%d", time.gmtime(ts))

    if cfg["tier"] == "local_daily":
        return {
            "ok": True,
            "code": "LOCAL_TIER_OK",
            "reason": "local daily engine ($0 marginal cloud burn)",
            "tier": "local_daily",
            "cap": None,
            "used": 0,
            "remaining": None,
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    eff_env = os.environ if env is None else env
    if eff_env.get("HERMES_CRON_JOB") or eff_env.get("CRON_MODE"):
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": f"{CLOUD_GUARD_DENY}: cloud specialists are banned inside cron runs.",
            "tier": "cloud_specialist",
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    if wake_reason not in SANCTIONED_CLOUD_REASONS:
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": (
                f"{CLOUD_GUARD_DENY}: routine 6h wave keeps cloud specialist {agent} asleep "
                f"(wake_reason={wake_reason!r}; allowed={sorted(SANCTIONED_CLOUD_REASONS)})."
            ),
            "tier": "cloud_specialist",
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    if max_steps is None or max_steps < 1 or max_steps > MAX_CLOUD_STEPS:
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": (
                f"{CLOUD_GUARD_DENY}: max_steps={max_steps!r} violates <= {MAX_CLOUD_STEPS} "
                f"bounded step limit for cloud specialists."
            ),
            "tier": "cloud_specialist",
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    day_path = resolved_dir / f"cloud_wakes_{utc_day}.json"
    meta_path = resolved_dir / "cloud_wakes_meta.json"
    day_state = _read_json(day_path, {"by_agent": {}, "total": 0, "last_maintenance_ts": {}})
    meta_state = _read_json(meta_path, {"last_maintenance_ts": {}})

    by_agent = day_state.get("by_agent", {})
    agent_used = int(by_agent.get(agent, 0))
    total_used = int(day_state.get("total", 0))
    agent_cap = int(cfg["daily_cap"])

    if wake_reason == "rig_maintenance_24h":
        last_maint = meta_state.get("last_maintenance_ts", {}).get(agent)
        if last_maint is None:
            last_maint = day_state.get("last_maintenance_ts", {}).get(agent)
        if last_maint is not None and (ts - int(last_maint)) < MAINTENANCE_COOLDOWN_SEC:
            elapsed = ts - int(last_maint)
            return {
                "ok": False,
                "code": CLOUD_GUARD_DENY,
                "reason": (
                    f"{CLOUD_GUARD_DENY}: {agent} rig_maintenance_24h cooldown active "
                    f"({elapsed}s < {MAINTENANCE_COOLDOWN_SEC}s)."
                ),
                "tier": "cloud_specialist",
                "cap": agent_cap,
                "used": agent_used,
                "fleet_used": total_used,
                "fleet_cap": FLEET_DAILY_CLOUD_CAP,
                "utc_day": utc_day,
                "state_dir": str(resolved_dir),
            }

    if agent_used >= agent_cap:
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": f"{CLOUD_GUARD_DENY}: {agent} daily cloud wake cap reached ({agent_used}/{agent_cap}).",
            "tier": "cloud_specialist",
            "cap": agent_cap,
            "used": agent_used,
            "fleet_used": total_used,
            "fleet_cap": FLEET_DAILY_CLOUD_CAP,
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    if total_used >= FLEET_DAILY_CLOUD_CAP:
        return {
            "ok": False,
            "code": CLOUD_GUARD_DENY,
            "reason": f"{CLOUD_GUARD_DENY}: fleet daily cloud wake cap reached ({total_used}/{FLEET_DAILY_CLOUD_CAP}).",
            "tier": "cloud_specialist",
            "cap": agent_cap,
            "used": agent_used,
            "fleet_used": total_used,
            "fleet_cap": FLEET_DAILY_CLOUD_CAP,
            "utc_day": utc_day,
            "state_dir": str(resolved_dir),
        }

    return {
        "ok": True,
        "code": "CLOUD_GUARD_ALLOW",
        "reason": f"cloud specialist wake sanctioned ({wake_reason}, steps<={max_steps})",
        "tier": "cloud_specialist",
        "cap": agent_cap,
        "used": agent_used,
        "remaining": agent_cap - agent_used,
        "fleet_used": total_used,
        "fleet_cap": FLEET_DAILY_CLOUD_CAP,
        "utc_day": utc_day,
        "state_dir": str(resolved_dir),
    }


def dispatch_baton(
    agent: str,
    card_id: str,
    title: str,
    tasks: list[str] | tuple[str, ...],
    *,
    wake_reason: str | None = None,
    max_steps: int | None = None,
    telegram_block: str | None = None,
    mute_telegram: bool = False,
    replace_telegram: bool = False,
    dry_run: bool = False,
    state_dir: str | os.PathLike[str] | None = None,
    now_ts: int | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build and verify dual-mode dispatch (Telegram prompt + guru-dispatch/v1 baton)."""
    try:
        resolved_dir = resolve_state_dir(state_dir, env)
    except ValueError as exc:
        return {"ok": False, "code": "HARDLOCK_DENY", "reason": str(exc)}

    ts = int(time.time() if now_ts is None else now_ts)
    utc_day = time.strftime("%Y-%m-%d", time.gmtime(ts))
    utc_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))

    if TELEGRAM_FIRST_LAW is not True or mute_telegram or replace_telegram:
        return {
            "ok": False,
            "code": "TELEGRAM_FIRST_LAW_VIOLATION",
            "reason": "TELEGRAM_FIRST_LAW=True forbids muting or replacing Telegram prompts.",
            "telegram_first_law": TELEGRAM_FIRST_LAW,
            "state_dir": str(resolved_dir),
        }

    if agent not in AGENTS:
        return {
            "ok": False,
            "code": TELEGRAM_HYGIENE_DENY,
            "reason": f"Unknown agent '{agent}'.",
            "state_dir": str(resolved_dir),
        }

    task_list = [str(t) for t in tasks]
    block = (
        build_telegram_block(
            agent,
            card_id,
            title,
            task_list,
            max_steps=max_steps,
            wake_reason=wake_reason,
            now_ts=ts,
        )
        if telegram_block is None
        else telegram_block
    )

    ok_tg, tg_code, tg_reason = validate_telegram_block(
        agent,
        card_id,
        block,
        mute_telegram=mute_telegram,
        replace_telegram=replace_telegram,
    )
    if not ok_tg:
        _append_audit(
            resolved_dir,
            {
                "ts": ts,
                "utc_day": utc_day,
                "card": card_id,
                "agent": agent,
                "tier": AGENTS[agent]["tier"],
                "ok": False,
                "code": tg_code,
                "reason": tg_reason,
                "telegram_chars": len(block) if isinstance(block, str) else 0,
                "dry_run": dry_run,
            },
        )
        return {
            "ok": False,
            "code": tg_code,
            "reason": tg_reason,
            "telegram_first_law": TELEGRAM_FIRST_LAW,
            "state_dir": str(resolved_dir),
        }

    guard = evaluate_cloud_guard(
        agent,
        wake_reason=wake_reason,
        max_steps=max_steps,
        state_dir=resolved_dir,
        now_ts=ts,
        env=env,
    )
    if not guard["ok"]:
        _append_audit(
            resolved_dir,
            {
                "ts": ts,
                "utc_day": utc_day,
                "card": card_id,
                "agent": agent,
                "tier": AGENTS[agent]["tier"],
                "ok": False,
                "code": guard["code"],
                "reason": guard["reason"],
                "telegram_chars": len(block),
                "dry_run": dry_run,
            },
        )
        return {
            "ok": False,
            "code": guard["code"],
            "reason": guard["reason"],
            "telegram_first_law": TELEGRAM_FIRST_LAW,
            "state_dir": str(resolved_dir),
        }

    cfg = AGENTS[agent]
    baton_core = {
        "schema": SCHEMA,
        "telegram_first_law": TELEGRAM_FIRST_LAW,
        "ts": ts,
        "utc_day": utc_day,
        "utc_iso": utc_iso,
        "card_id": card_id,
        "agent": agent,
        "handle": cfg["handle"],
        "tier": cfg["tier"],
        "title": title,
        "tasks": task_list,
        "wake_reason": wake_reason or ("wave_6h" if cfg["tier"] == "local_daily" else None),
        "max_steps": max_steps if max_steps is not None else (
            MAX_CLOUD_STEPS if cfg["tier"] == "cloud_specialist" else 29
        ),
        "telegram_block": block,
        "telegram_chars": len(block),
    }
    canonical = json.dumps(baton_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    baton_sha256 = hashlib.sha256(canonical).hexdigest()
    baton = {**baton_core, "baton_sha256": baton_sha256}

    if not dry_run:
        if cfg["tier"] == "cloud_specialist":
            day_path = resolved_dir / f"cloud_wakes_{utc_day}.json"
            meta_path = resolved_dir / "cloud_wakes_meta.json"
            day_state = _read_json(
                day_path, {"by_agent": {}, "total": 0, "last_maintenance_ts": {}}
            )
            meta_state = _read_json(meta_path, {"last_maintenance_ts": {}})

            by_agent = dict(day_state.get("by_agent", {}))
            by_agent[agent] = int(by_agent.get(agent, 0)) + 1
            day_maint = dict(day_state.get("last_maintenance_ts", {}))
            meta_maint = dict(meta_state.get("last_maintenance_ts", {}))
            if wake_reason == "rig_maintenance_24h":
                day_maint[agent] = ts
                meta_maint[agent] = ts

            day_state["by_agent"] = by_agent
            day_state["total"] = int(day_state.get("total", 0)) + 1
            day_state["last_maintenance_ts"] = day_maint
            meta_state["last_maintenance_ts"] = meta_maint

            _write_json_atomic(day_path, day_state)
            _write_json_atomic(meta_path, meta_state)

        _append_audit(
            resolved_dir,
            {
                "ts": ts,
                "utc_day": utc_day,
                "card": card_id,
                "agent": agent,
                "tier": cfg["tier"],
                "ok": True,
                "code": guard["code"],
                "baton_sha256": baton_sha256,
                "telegram_chars": len(block),
            },
        )

    return {
        "ok": True,
        "code": guard["code"],
        "schema": SCHEMA,
        "telegram_first_law": TELEGRAM_FIRST_LAW,
        "telegram_block": block,
        "baton": baton,
        "baton_sha256": baton_sha256,
        "dry_run": dry_run,
        "state_dir": str(resolved_dir),
    }


def run_selftests(verbose: bool = True) -> tuple[int, list[str]]:
    """Run the 6/6 offline selftest suite inside an isolated temp directory."""
    results: list[str] = []
    base_ts = 1_796_688_000  # 2026-12-08T00:00:00Z

    with tempfile.TemporaryDirectory(prefix="guru_dispatch_selftest_") as tmpdir:
        sdir = pathlib.Path(tmpdir) / "state"
        clean_env: dict[str, str] = {}

        # T1: TELEGRAM_FIRST_LAW immutable + dual-mode payload
        assert TELEGRAM_FIRST_LAW is True
        r1 = dispatch_baton(
            "Flux",
            "t_a1b2c3d4",
            "PC merge queue",
            ["Adjudicate PR #300", "Sync SWARM_TRUTH.json"],
            state_dir=sdir,
            now_ts=base_ts,
            env=clean_env,
        )
        assert r1["ok"] is True, r1
        assert r1["telegram_first_law"] is True
        assert r1["baton"]["schema"] == SCHEMA
        assert r1["baton"]["telegram_first_law"] is True
        assert "@ValorEthosBot" in r1["telegram_block"]
        r1_mute = dispatch_baton(
            "Flux",
            "t_a1b2c3d4",
            "PC merge queue",
            ["Adjudicate PR #300"],
            mute_telegram=True,
            state_dir=sdir,
            now_ts=base_ts,
            env=clean_env,
        )
        assert r1_mute["ok"] is False and r1_mute["code"] == "TELEGRAM_FIRST_LAW_VIOLATION"
        r1_rep = dispatch_baton(
            "Flux",
            "t_a1b2c3d4",
            "PC merge queue",
            ["Adjudicate PR #300"],
            replace_telegram=True,
            state_dir=sdir,
            now_ts=base_ts,
            env=clean_env,
        )
        assert r1_rep["ok"] is False and r1_rep["code"] == "TELEGRAM_FIRST_LAW_VIOLATION"
        results.append("PASS [1/6] T1_telegram_first_law_immutable")

        # T2: Telegram hygiene gates (no leading @ or /, <3500 chars, card format, single @handle)
        ok_at, code_at, _ = validate_telegram_block(
            "Flux", "t_a1b2c3d4", "@ValorEthosBot start line violation"
        )
        assert not ok_at and code_at == TELEGRAM_HYGIENE_DENY
        ok_slash, code_slash, _ = validate_telegram_block(
            "Flux", "t_a1b2c3d4", "SWARM ORDER\n/guru invalid slash start\nAssigned: @ValorEthosBot"
        )
        assert not ok_slash and code_slash == TELEGRAM_HYGIENE_DENY
        ok_len, code_len, _ = validate_telegram_block(
            "Flux", "t_a1b2c3d4", "Assigned @ValorEthosBot " + ("x" * MAX_TELEGRAM_CHARS)
        )
        assert not ok_len and code_len == TELEGRAM_HYGIENE_DENY
        ok_card, code_card, _ = validate_telegram_block(
            "Flux", "bad_card", "SWARM ORDER @ValorEthosBot"
        )
        assert not ok_card and code_card == TELEGRAM_HYGIENE_DENY
        ok_cross, code_cross, _ = validate_telegram_block(
            "Flux",
            "t_a1b2c3d4",
            "SWARM ORDER\nAssigned: @ValorEthosBot\nDo not wake @FluxHermesSubBot",
        )
        assert not ok_cross and code_cross == TELEGRAM_HYGIENE_DENY
        results.append("PASS [2/6] T2_telegram_hygiene_enforcement")

        # T3: Cloud guard denies routine 6h waves and cron jobs across Nimbus, Harley, Qwen4Max
        for cloud_agent in ("Nimbus", "Harley", "Qwen4Max"):
            d_routine = dispatch_baton(
                cloud_agent,
                "t_b2c3d4e5",
                "Routine 6h check",
                ["Check tree"],
                wake_reason="routine_6h",
                max_steps=8,
                state_dir=sdir,
                now_ts=base_ts,
                env=clean_env,
            )
            assert d_routine["ok"] is False and d_routine["code"] == CLOUD_GUARD_DENY, d_routine
            d_none = dispatch_baton(
                cloud_agent,
                "t_b2c3d4e5",
                "Routine unset check",
                ["Check tree"],
                wake_reason=None,
                max_steps=8,
                state_dir=sdir,
                now_ts=base_ts,
                env=clean_env,
            )
            assert d_none["ok"] is False and d_none["code"] == CLOUD_GUARD_DENY, d_none
            d_cron = dispatch_baton(
                cloud_agent,
                "t_b2c3d4e5",
                "Cron wake attempt",
                ["Check tree"],
                wake_reason="security_gate",
                max_steps=8,
                state_dir=sdir,
                now_ts=base_ts,
                env={"HERMES_CRON_JOB": "1"},
            )
            assert d_cron["ok"] is False and d_cron["code"] == CLOUD_GUARD_DENY, d_cron
        results.append("PASS [3/6] T3_cloud_guard_denies_routine_and_cron")

        # T4: Cloud guard enforces <=15 step bound
        d_over = dispatch_baton(
            "Harley",
            "t_c3d4e5f6",
            "Security gate",
            ["Validate invariant"],
            wake_reason="security_gate",
            max_steps=16,
            state_dir=sdir,
            now_ts=base_ts,
            env=clean_env,
        )
        assert d_over["ok"] is False and d_over["code"] == CLOUD_GUARD_DENY, d_over
        d_ok = dispatch_baton(
            "Harley",
            "t_c3d4e5f6",
            "Security gate",
            ["Validate invariant"],
            wake_reason="security_gate",
            max_steps=12,
            state_dir=sdir,
            now_ts=base_ts,
            env=clean_env,
        )
        assert d_ok["ok"] is True and d_ok["code"] == "CLOUD_GUARD_ALLOW", d_ok
        results.append("PASS [4/6] T4_cloud_guard_enforces_15_step_bound")

        # T5: Daily cloud wake cap (1/day) + 24h rig_maintenance_24h cooldown across midnight
        t_late_day1 = base_ts + 20 * 3600  # 20:00Z day 1
        d_m1 = dispatch_baton(
            "Nimbus",
            "t_d4e5f6a7",
            "PC rig check",
            ["Verify worktree hygiene"],
            wake_reason="rig_maintenance_24h",
            max_steps=10,
            state_dir=sdir,
            now_ts=t_late_day1,
            env=clean_env,
        )
        assert d_m1["ok"] is True and d_m1["code"] == "CLOUD_GUARD_ALLOW", d_m1
        d_m2 = dispatch_baton(
            "Nimbus",
            "t_d4e5f6a8",
            "Same-day blocker",
            ["Retry blocker"],
            wake_reason="env_blocker",
            max_steps=10,
            state_dir=sdir,
            now_ts=t_late_day1 + 60,
            env=clean_env,
        )
        assert d_m2["ok"] is False and d_m2["code"] == CLOUD_GUARD_DENY, d_m2
        t_early_day2 = base_ts + 25 * 3600  # 01:00Z day 2 (5h later: new UTC day, <24h since maint)
        d_m_cd = dispatch_baton(
            "Nimbus",
            "t_d4e5f6a9",
            "Too-soon rig check",
            ["Check worktree again"],
            wake_reason="rig_maintenance_24h",
            max_steps=10,
            state_dir=sdir,
            now_ts=t_early_day2,
            env=clean_env,
        )
        assert d_m_cd["ok"] is False and d_m_cd["code"] == CLOUD_GUARD_DENY, d_m_cd
        d_m_em = dispatch_baton(
            "Nimbus",
            "t_d4e5f6aa",
            "Day2 env blocker",
            ["Fix missing binary"],
            wake_reason="env_blocker",
            max_steps=10,
            state_dir=sdir,
            now_ts=t_early_day2 + 60,
            env=clean_env,
        )
        assert d_m_em["ok"] is True and d_m_em["code"] == "CLOUD_GUARD_ALLOW", d_m_em
        results.append("PASS [5/6] T5_daily_cloud_wake_caps_and_24h_cooldown")

        # T6: Local daily tier unaffected by cloud saturation + 64-hex hash + Hard Lock guard
        for local_agent in ("Flux", "Xixi", "Aeye"):
            d_loc = dispatch_baton(
                local_agent,
                "t_e5f6a7b8",
                "6h daily lane",
                ["Execute local priority"],
                state_dir=sdir,
                now_ts=t_late_day1 + 120,
                env=clean_env,
            )
            assert d_loc["ok"] is True and d_loc["code"] == "LOCAL_TIER_OK", d_loc
            assert re.fullmatch(r"[0-9a-f]{64}", d_loc["baton_sha256"])
        for bad_dir in (
            "/tmp/repo/handoff/for_ag/out",
            "/tmp/repo/handoff/from_ag/in",
            "/tmp/.env.local",
        ):
            d_hl = dispatch_baton(
                "Flux",
                "t_e5f6a7b8",
                "Hard lock probe",
                ["Should fail"],
                state_dir=bad_dir,
                now_ts=base_ts,
                env=clean_env,
            )
            assert d_hl["ok"] is False and d_hl["code"] == "HARDLOCK_DENY", d_hl
        results.append("PASS [6/6] T6_local_daily_tier_unaffected_and_hardlock_safe")

    if verbose:
        for line in results:
            print(line)
        print(f"GURU_DISPATCHER SELF-TEST: {len(results)}/6 PASS")
    return 0, results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Dual-mode Telegram-first V3Guru dispatcher")
    ap.add_argument("--self-test", action="store_true", help="Run 6/6 offline invariant selftests")
    ap.add_argument("--agent", choices=tuple(AGENTS.keys()))
    ap.add_argument("--card", help="Swarm-Card id (t_<8hex>)")
    ap.add_argument("--title", default="6h Kaizen Dispatch")
    ap.add_argument("--task", action="append", default=[], help="Task item (repeatable)")
    ap.add_argument("--wake-reason", default=None, help="Sanctioned cloud wake reason")
    ap.add_argument("--max-steps", type=int, default=None)
    ap.add_argument("--state-dir", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        rc, _ = run_selftests(verbose=True)
        return rc

    if not args.agent or not args.card:
        ap.error("--agent and --card are required unless --self-test is specified")

    res = dispatch_baton(
        args.agent,
        args.card,
        args.title,
        args.task or ["Execute assigned wave checklist"],
        wake_reason=args.wake_reason,
        max_steps=args.max_steps,
        dry_run=args.dry_run,
        state_dir=args.state_dir,
    )
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        if not res["ok"]:
            print(f"{res['code']}: {res['reason']}", file=sys.stderr)
            return 1
        print(res["telegram_block"])
        print(f"\n[dispatch] schema={res['schema']} sha256={res['baton_sha256']} code={res['code']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
