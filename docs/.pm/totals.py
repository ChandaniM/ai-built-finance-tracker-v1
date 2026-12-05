#!/usr/bin/env python3
"""Recalculate task totals from docs/04-plan.md section 3.

Reads only the plan file inside this project. Groups tasks by the nearest
"### " heading: S0..Sn (MVP-local, every sprint heading found in the plan),
Deferred (E10), Deploy (Deploy group).
Prints per-sprint counts, hours (point, low, high), design-dependent counts,
and verified progress = tasks with status "Verified (by tester)" / total.
"""
import re
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parent.parent / "04-plan.md"
VERIFIED = "Verified (by tester)"
# Fixed status words only (CLAUDE.md). Annotations go in the manager report, not the cell.
STATUSES = {"Not started", "In progress", "Blocked", "Done (self-reported)", VERIFIED}
EST_RE = re.compile(r"^\s*(\d+)\s*\((\d+)\s*-\s*(\d+)\)\s*$")


def parse(path):
    tasks = []
    group = None
    in_section3 = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_section3 = line.startswith("## 3.")
            if not in_section3:
                group = None
            continue
        if not in_section3:
            continue
        if line.startswith("### "):
            head = line[4:].strip()
            if re.match(r"S\d+\b", head):
                group = head.split()[0]
            elif head.startswith("Deferred"):
                group = "Deferred"
            elif head.startswith("Deploy"):
                group = "Deploy"
            else:
                group = None
            continue
        if not line.startswith("| T-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 9:
            sys.exit(f"Bad row ({len(cells)} cells): {line}")
        tid, title, epic, est, deps, ac, design, role, status = cells
        if status not in STATUSES:
            sys.exit(f"Non-standard status for {tid}: {status!r} (fixed status words only)")
        m = EST_RE.match(est)
        if not m:
            sys.exit(f"Bad estimate for {tid}: {est}")
        tasks.append(dict(id=tid, group=group, point=int(m[1]),
                          low=int(m[2]), high=int(m[3]),
                          design=design.lower().startswith("yes"),
                          role=role, status=status))
    return tasks


def summarise(rows):
    return dict(n=len(rows),
                point=sum(t["point"] for t in rows),
                low=sum(t["low"] for t in rows),
                high=sum(t["high"] for t in rows),
                design=sum(t["design"] for t in rows),
                verified=sum(t["status"] == VERIFIED for t in rows))


def main():
    tasks = parse(PLAN)
    ids = [t["id"] for t in tasks]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        sys.exit(f"Duplicate IDs: {sorted(dupes)}")

    # Sprints are discovered from the plan (every "### S<n>" group present), not hard-coded.
    sprints = sorted({t["group"] for t in tasks if t["group"] and re.fullmatch(r"S\d+", t["group"])},
                     key=lambda s: int(s[1:]))
    print("Sprint | Tasks | Design-dep | Hours point | Low | High | Role split (dev/devops/tester)")
    mvp_rows = []
    for s in sprints:
        rows = [t for t in tasks if t["group"] == s]
        mvp_rows += rows
        r = summarise(rows)
        roles = {k: sum(t["point"] for t in rows if t["role"].split()[0] == k)
                 for k in ("developer", "devops", "tester")}
        print(f"{s} | {r['n']} | {r['design']} | {r['point']} | {r['low']} | {r['high']} | "
              f"{roles['developer']}/{roles['devops']}/{roles['tester']}")

    m = summarise(mvp_rows)
    print(f"MVP-local total | {m['n']} | {m['design']} | {m['point']} | {m['low']} | {m['high']}")
    for g in ("Deferred", "Deploy"):
        r = summarise([t for t in tasks if t["group"] == g])
        print(f"{g} (not in MVP-local) | {r['n']} | {r['design']} | {r['point']} | {r['low']} | {r['high']}")

    ungrouped = [t["id"] for t in tasks if t["group"] is None]
    if ungrouped:
        sys.exit(f"Tasks outside a known group: {ungrouped}")

    v = m["verified"]
    print(f"Progress (MVP-local): {v} of {m['n']} tasks Verified = {100 * v / m['n']:.1f}%")
    total_all = len(tasks)
    print(f"Progress (all rows incl. deferred and deploy): {v} of {total_all}")


if __name__ == "__main__":
    main()
