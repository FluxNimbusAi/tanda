#!/usr/bin/env python3
"""ag_report_audit.py — deterministic integrity auditor for AG from_ag drops (v2).

BUS COPY (charter 2026-12-05, #general health sprint): canonical home for the
schema so any node can run audits without re-reading chat. Live instance:
antigravity-workbench/scripts/report_audit.py — if they diverge, this file wins.

Codifies the 2026-12-05 lesson: a report is only as valid as the task bytes it
scored. For every handoff/from_ag/**/REPORT.json we recompute ON DISK:
  1. source_task sha256  — resolve the cited path (for_ag, then _archive);
     STALE-PIN    = file lives but hash moved (task superseded since scoring)
     ARCHIVED-pin = file only exists under for_ag/_archive
     TASK-MISSING = gone entirely
  2. bridge_law sha256   — matches current handoff/for_ag/bridge_law.json
  3. UNPINNED            — report cites no source_task hash (soft note only)
  4. file census         — per-run file count + total bytes
Hash convention: raw bytes OR LF-normalized bytes both count as MATCH
(swarm receipts use sha256_LF; files on disk may carry CRLF — v1 false-positive).
Exit 0 = no hard flags; 1 = at least one FLAGGED row.
Usage: python report_audit.py [workbench_root]
"""
import hashlib
import json
import sys
from pathlib import Path


def hashes(p: Path):
    raw = p.read_bytes()
    return hashlib.sha256(raw).hexdigest(), hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def resolve(root: Path, src: str):
    name = Path(src).name
    for cand in (root / src, root / "handoff" / "for_ag" / name, root / "handoff" / "for_ag" / "_archive" / name):
        if cand.exists():
            return cand, ("_archive" in str(cand))
    return None, None


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    from_ag, for_ag = root / "handoff" / "from_ag", root / "handoff" / "for_ag"
    law = for_ag / "bridge_law.json"
    law_raw, law_lf = hashes(law) if law.exists() else (None, None)
    rows, bad = [], 0
    for rpt in sorted(from_ag.glob("**/REPORT.json")):
        drop = "/".join(rpt.parent.parts[-2:]) if rpt.parent != from_ag else rpt.parent.name
        try:
            d = json.loads(rpt.read_text(encoding="utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            rows.append((drop, "ERROR", f"unparseable: {e}", "", ""))
            bad += 1
            continue
        flags = []
        # pin field aliases observed live (bridge law v1 vs v2 report dialects)
        src = d.get("source_task_path") or (f"handoff/for_ag/{d['task_id']}.json" if d.get("task_id") else None)
        want = d.get("source_task_sha256") or d.get("task_sha256")
        if want:
            if not src:
                flags.append("PIN-NO-PATH")
            else:
                live, archived = resolve(root, src)
                if live is None:
                    flags.append("TASK-MISSING")
                else:
                    a, b = hashes(live)
                    if want not in (a, b):
                        # merge-gate v3 (Flux ruling 2026-12-05): if the card's disk mtime
                        # is AFTER the report ts, staleness is a card EDIT, not AG lag.
                        why = ""
                        try:
                            import datetime as _dt
                            card_m = _dt.datetime.fromtimestamp(live.stat().st_mtime, _dt.timezone.utc)
                            rep = _dt.datetime.fromisoformat(str(d.get("ts", "")).replace("Z", "+00:00"))
                            if card_m > rep:
                                why = "(card edited post-run)"
                        except Exception:
                            pass
                        flags.append(("ARCHIVED-pin" if archived else "STALE-PIN") + why)
        else:
            flags.append("UNPINNED")
        got = d.get("bridge_law_sha256")
        if got and law_raw and got not in (law_raw, law_lf):
            flags.append("BRIDGE-LAW-MISMATCH")
        files = [f for f in rpt.parent.rglob("*") if f.is_file()]
        total = sum(f.stat().st_size for f in files)
        verdict = str(d.get("verdict", ""))
        flagged = any(not f.startswith("UNPINNED") for f in flags)
        status = "FLAG" if flagged else ("OK(unpinned)" if flags else "OK")
        bad += 1 if flagged else 0
        rows.append((drop, status, verdict[:56] + ("..." if len(verdict) > 56 else ""),
                     f"{len(files)}f/{total}B", ";".join(flags) or "-"))
    w = max((len(r[0]) for r in rows), default=10)
    print(f"{'drop'.ljust(w)}  status        files          verdict")
    for r in rows:
        print(f"{r[0].ljust(w)}  {r[1]:12}  {r[3]:12}  {r[2]}  {r[4] if len(r) > 4 else ''}")
    print(f"\naudit: {len(rows)} reports, {bad} hard-flagged")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
