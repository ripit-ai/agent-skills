#!/usr/bin/env python3
"""Summarize a momus run from its SQLite DB, and optionally extract its images.

The HTML report is built for humans; this reads the same rows an agent needs:
status, score, the gate that applied, change regions, and size differences.

  python3 momus_results.py [DB] [--run ID] [--all] [--extract DIR]

DB defaults to ./momus.sqlite. Without --all, only rows that need attention
(failed, error, added, removed, unstable) are listed. --extract writes
<target>@<width>.{dev,prod,diff}.png for every listed row, so they can be
opened and looked at.
"""
import argparse
import json
import os
import re
import sqlite3
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db", nargs="?", default="momus.sqlite")
    ap.add_argument("--run", type=int, help="run id (default: latest)")
    ap.add_argument("--all", action="store_true", help="list passing rows too")
    ap.add_argument("--extract", metavar="DIR", help="write dev/prod/diff PNGs here")
    args = ap.parse_args()

    if not os.path.exists(args.db):
        print(f"no such DB: {args.db}", file=sys.stderr)
        return 2
    # Read-only: never migrate or touch a DB that momus owns.
    db = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    runs = db.execute("SELECT id, status, started_at, dev_base_url, prod_base_url FROM runs ORDER BY id").fetchall()
    if not runs:
        print("no runs in DB", file=sys.stderr)
        return 2
    run = next((r for r in runs if r["id"] == args.run), None) if args.run else runs[-1]
    if run is None:
        print(f"no run {args.run}; available: {[r['id'] for r in runs]}", file=sys.stderr)
        return 2

    rows = db.execute(
        """SELECT * FROM comparisons WHERE run_id = ?
           ORDER BY CASE status WHEN 'error' THEN 0 WHEN 'added' THEN 1 WHEN 'removed' THEN 1 ELSE 2 END,
                    diff_score DESC""",
        (run["id"],),
    ).fetchall()

    def needs_attention(r) -> bool:
        return r["status"] != "ok" or not r["passed"]

    counts: dict[str, int] = {}
    for r in rows:
        key = "failed" if r["status"] == "ok" and not r["passed"] else ("passed" if r["status"] == "ok" else r["status"])
        counts[key] = counts.get(key, 0) + 1

    print(f"run #{run['id']} ({run['status']}, {run['started_at']})")
    print(f"  dev  {run['dev_base_url']}\n  prod {run['prod_base_url']}")
    print("  " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + f"  (runs in DB: {[r['id'] for r in runs]})")
    print()

    listed = [r for r in rows if args.all or needs_attention(r)]
    if not listed:
        print("nothing needs attention")
    for r in listed:
        verdict = r["status"].upper() if r["status"] != "ok" else ("PASS" if r["passed"] else "FAIL")
        score = f"{r['diff_score'] * 100:.2f}%" if r["diff_score"] is not None else "-"
        gate = f"{r['fail_score'] * 100:.2f}%" if r["fail_score"] is not None else "-"
        print(f"{verdict:8} {r['label']} @ {r['viewport']}px  score {score} (gate {gate})")
        if r["error"]:
            print(f"         error: {r['error']}")
        if r["region_count"]:
            regions = json.loads(r["regions_json"] or "[]")
            boxes = "; ".join(f"{b['width']}x{b['height']} at ({b['x']},{b['y']})" for b in regions[:5])
            more = f" (+{r['region_count'] - 5} more)" if r["region_count"] > 5 else ""
            print(f"         {r['region_count']} changed region(s): {boxes}{more}")
        if r["dev_height"] and r["prod_height"] and r["dev_height"] != r["prod_height"]:
            d = r["dev_height"] - r["prod_height"]
            print(f"         dev is {abs(d)}px {'taller' if d > 0 else 'shorter'} than prod (pad band reads as change)")
        if r["retries"]:
            print(f"         needed {r['retries']} retr{'y' if r['retries'] == 1 else 'ies'}")
        print(f"         dev  {r['dev_url']}\n         prod {r['prod_url']}")

    if args.extract:
        os.makedirs(args.extract, exist_ok=True)
        written = 0
        for r in listed:
            stem = re.sub(r"[^A-Za-z0-9._-]+", "_", r["target_id"]).strip("_") or "root"
            for side in ("dev", "prod", "diff"):
                blob = r[f"{side}_image"]
                if blob:
                    with open(os.path.join(args.extract, f"{stem}@{r['viewport']}.{side}.png"), "wb") as f:
                        f.write(blob)
                    written += 1
        print(f"\nwrote {written} image(s) to {args.extract}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
