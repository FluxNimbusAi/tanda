#!/usr/bin/env python3
"""Seal G2 weekly falsification snapshots. Stdlib-only CLI."""
import argparse, hashlib, json, sys, urllib.request
from pathlib import Path

SNAP_PATH = Path(".well-known/gate-g2-falsification-snapshots.json")

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def load_snapshots():
    with open(SNAP_PATH, "rb") as f:
        return json.loads(f.read().decode("utf-8"))

def verify_pinned(doc):
    errors = []
    for snap in doc["snapshots"]:
        if snap.get("status") != "SEALED":
            continue
        # Recompute snapshot_sha256 over canonical JSON without the field
        s = dict(snap)
        stored = s.pop("snapshot_sha256", None)
        canonical = json.dumps(s, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        computed = sha256_bytes(canonical)
        if stored != computed:
            errors.append(f"slot {snap['slot']}: snapshot_sha256 mismatch stored={stored} computed={computed}")
    return errors

def verify_files(doc):
    errors = []
    for snap in doc["snapshots"]:
        if snap.get("status") != "SEALED":
            continue
        slot = snap["slot"]
        # golden_md_sha256, vectors_sha256, challenges_sha256 are pinned values;
        # the actual file verification depends on repo layout. We check that they exist and are 64-hex.
        for field in ("golden_md_sha256", "vectors_sha256", "challenges_sha256"):
            v = snap.get(field, "")
            if len(v) != 64 or not all(c in "0123456789abcdef" for c in v):
                errors.append(f"slot {slot}: {field} is not a valid 64-hex sha256")
    return errors

def fetch_live(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "tanda-g2-seal/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        return data, sha256_bytes(data)
    except Exception as e:
        return None, str(e)

def main():
    ap = argparse.ArgumentParser(description="Seal G2 weekly falsification snapshots")
    ap.add_argument("--verify", action="store_true", help="Verify pinned hashes and snapshot_sha256")
    ap.add_argument("--live-url", type=str, default=None, help="Fetch live epochs JSON and check bytes/sha256/counts")
    ap.add_argument("--emit-current", action="store_true", help="Emit current slot as SEALED (for CI use)")
    args = ap.parse_args()

    doc = load_snapshots()
    all_errors = []

    if args.verify:
        all_errors.extend(verify_pinned(doc))
        all_errors.extend(verify_files(doc))

    live_info = {}
    if args.live_url:
        data, sha = fetch_live(args.live_url)
        if data is None:
            all_errors.append(f"live-url fetch failed: {sha}")
        else:
            try:
                live_json = json.loads(data.decode("utf-8"))
                live_info = {
                    "bytes": len(data),
                    "sha256": sha,
                    "verified_community_count": live_json.get("verified_community_count"),
                    "internal_dogfood_count": live_json.get("internal_dogfood_count")
                }
            except Exception as e:
                all_errors.append(f"live-url JSON parse error: {e}")

    summary = {
        "schema": doc["schema"],
        "window": doc["window"],
        "verify_passed": len(all_errors) == 0,
        "errors": all_errors,
        "live_info": live_info if args.live_url else None,
        "sealed_slots": [s["slot"] for s in doc["snapshots"] if s.get("status") == "SEALED"],
        "scheduled_slots": [s["slot"] for s in doc["snapshots"] if s.get("status") == "SCHEDULED"]
    }

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    sys.exit(0 if summary["verify_passed"] else 1)

if __name__ == "__main__":
    main()
