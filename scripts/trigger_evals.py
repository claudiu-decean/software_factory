#!/usr/bin/env python3
"""Trigger evals: does the right skill load for each prompt? (stdlib only)

Reads evals/<skill>.json ("trigger_queries": [{"query", "should_trigger"}]),
installs the factory skills into a scratch project, and sends every query to
`claude -p` restricted to the Skill tool. A query triggers a skill when the
model calls Skill with that name. Each unique query runs once per --runs and is
scored against every eval that lists it, so near-miss pairs cost nothing extra.

A should-trigger query passes when its trigger rate is above 0.5; a
should-not-trigger query passes when it is at or below 0.5.

Usage:
  python3 scripts/trigger_evals.py [--skills a,b] [--runs 1] [--model haiku]
                                   [--jobs 6] [--min-rate 0.8] [--json out.json]
                                   [--compare-skills-dir BASE_SKILLS] [--tolerance 0.05]
Exit 1 when the should-trigger pass rate is below --min-rate, or (with
--compare-skills-dir) more than --tolerance below the base skills' rate, or
the false-trigger rate is more than --tolerance above it. Both sets run in
the same pool, interleaved, because haiku's rates drift between runs.
Needs `claude` on PATH (override with $CLAUDE_BIN) and its auth
(ANTHROPIC_API_KEY in CI). Typical cost: well under $0.01 per query on haiku.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_evals(evals_dir: Path, only: set[str] | None) -> dict[str, list[dict]]:
    evals = {}
    for p in sorted(evals_dir.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        name = data["skill_name"]
        if only is None or name in only:
            evals[name] = data.get("trigger_queries", [])
    return evals


# What a factory-installed project says (templates' AGENTS.md "Software factory" section),
# so the eval sees the same context as a real project, not an empty folder.
PROJECT_CONTEXT = """# AGENTS.md

## Software factory
This repo uses the software factory skills. Start non-trivial work with the
`factory-workflow` skill; specs live in `docs/specs/<id>/`.
"""


def make_project(skills_dir: Path, bare: bool = False) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory(prefix="trigger-evals-")
    if not bare:
        (Path(tmp.name) / "CLAUDE.md").write_text(PROJECT_CONTEXT, encoding="utf-8")
    target = Path(tmp.name) / ".claude" / "skills"
    target.mkdir(parents=True)
    for d in sorted(skills_dir.iterdir()):
        if (d / "SKILL.md").is_file():
            (target / d.name).symlink_to(d.resolve(), target_is_directory=True)
    return tmp


def invoked_skills(query: str, cwd: str, model: str, timeout: int, turns: int = 4) -> tuple[list[str], float]:
    """Return (skills the model called, cost in USD) for one run."""
    cmd = [os.environ.get("CLAUDE_BIN", "claude"), "-p", query, "--setting-sources", "project",
           "--output-format", "stream-json", "--verbose", "--max-turns", str(turns),
           "--model", model, "--tools", "Skill"]
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                             stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return [], 0.0
    skills, cost = [], 0.0
    for line in out.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use" and block.get("name") == "Skill":
                    skills.append(str(block.get("input", {}).get("skill", "")).lstrip("/"))
        elif ev.get("type") == "result":
            cost = float(ev.get("total_cost_usd") or 0.0)
    return skills, cost


def score(evals: dict[str, list[dict]], hits: dict[str, list[list[str]]], runs: int) -> dict:
    per_skill, cases = {}, []
    for name, qs in sorted(evals.items()):
        pos = neg = pos_ok = neg_ok = 0
        for q in qs:
            rate = sum(name in s for s in hits[q["query"]]) / runs
            ok = rate > 0.5 if q["should_trigger"] else rate <= 0.5
            if q["should_trigger"]:
                pos, pos_ok = pos + 1, pos_ok + ok
            else:
                neg, neg_ok = neg + 1, neg_ok + ok
            if not ok:
                seen = sorted({s for run_ in hits[q["query"]] for s in run_})
                cases.append({"skill": name, "query": q["query"], "should_trigger": q["should_trigger"],
                              "rate": rate, "loaded": seen})
        per_skill[name] = {"trigger": f"{pos_ok}/{pos}", "false_trigger": f"{neg - neg_ok}/{neg}"}
    tp = sum(int(v["trigger"].split("/")[0]) for v in per_skill.values())
    tt = sum(int(v["trigger"].split("/")[1]) for v in per_skill.values())
    fp = sum(int(v["false_trigger"].split("/")[0]) for v in per_skill.values())
    ft = sum(int(v["false_trigger"].split("/")[1]) for v in per_skill.values())
    return {"trigger_rate": round(tp / tt, 3) if tt else 1.0,
            "false_trigger_rate": round(fp / ft, 3) if ft else 0.0,
            "per_skill": per_skill, "failures": cases}


def run(evals: dict[str, list[dict]], skills_dirs: list[Path], model: str, runs: int, jobs: int,
        timeout: int, bare: bool = False, turns: int = 4) -> list[dict]:
    """One report per skills dir. Calls for all dirs share one pool and are interleaved, so a
    paired comparison sees the same model behavior (haiku drifts between separate runs)."""
    queries = sorted({q["query"] for qs in evals.values() for q in qs})
    projects = [make_project(d, bare) for d in skills_dirs]
    try:
        tasks = [(k, q) for q in queries for _ in range(runs) for k in range(len(projects))]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            outs = list(pool.map(
                lambda t: invoked_skills(t[1], projects[t[0]].name, model, timeout, turns), tasks))
    finally:
        for p in projects:
            p.cleanup()
    reports = []
    for k in range(len(projects)):
        hits: dict[str, list[list[str]]] = defaultdict(list)
        cost = 0.0
        for (kk, q), (skills, c) in zip(tasks, outs):
            if kk == k:
                hits[q].append(skills)
                cost += c
        reports.append({"model": model, "runs": runs, "queries": len(queries), "cost_usd": round(cost, 4),
                        **score(evals, hits, runs)})
    return reports


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills", help="comma-separated skill names (default: all with evals)")
    ap.add_argument("--skills-dir", default=str(ROOT / "skills"))
    ap.add_argument("--evals-dir", default=str(ROOT / "evals"))
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--min-rate", type=float, default=0.8, help="minimum overall should-trigger pass rate")
    ap.add_argument("--json", help="also write the full report to this file")
    ap.add_argument("--compare-skills-dir",
                    help="also run these (base) skills, interleaved, and fail on a regression against them")
    ap.add_argument("--tolerance", type=float, default=0.05, help="allowed drop against the base")
    ap.add_argument("--max-turns", type=int, default=4,
                    help="turns allowed, so factory-workflow can route to the specific skill")
    ap.add_argument("--bare", action="store_true", help="empty project, without the AGENTS.md factory line")
    args = ap.parse_args()
    only = set(args.skills.split(",")) if args.skills else None
    evals = load_evals(Path(args.evals_dir), only)
    if not evals:
        print("no evals selected", file=sys.stderr)
        return 2
    dirs = [Path(args.skills_dir)] + ([Path(args.compare_skills_dir)] if args.compare_skills_dir else [])
    reports = run(evals, dirs, args.model, args.runs, args.jobs, args.timeout, args.bare, args.max_turns)
    report = reports[0]
    if len(reports) > 1:
        report["base"] = {k: reports[1][k] for k in ("trigger_rate", "false_trigger_rate", "per_skill", "cost_usd")}
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for f in report["failures"]:
        want = "should load" if f["should_trigger"] else "should NOT load"
        print(f"FAIL {f['skill']} ({want}, rate {f['rate']:.2f}, loaded {f['loaded'] or 'none'}): {f['query']}")
    print(f"trigger rate {report['trigger_rate']:.0%} · false-trigger rate {report['false_trigger_rate']:.0%} · "
          f"{report['queries']} queries x {report['runs']} run(s) · {report['model']} · ${report['cost_usd']}")
    code = 0 if report["trigger_rate"] >= args.min_rate else 1
    if code:
        print(f"trigger rate is below --min-rate {args.min_rate:.0%}")
    if len(reports) > 1:
        base = reports[1]
        print(f"base: trigger rate {base['trigger_rate']:.0%} · false-trigger rate "
              f"{base['false_trigger_rate']:.0%} · ${base['cost_usd']}")
        for k, v in report["per_skill"].items():
            if v != base["per_skill"].get(k):
                b = base["per_skill"].get(k, {})
                print(f"  {k}: trigger {b.get('trigger')} -> {v['trigger']}, "
                      f"false {b.get('false_trigger')} -> {v['false_trigger']}")
        if report["trigger_rate"] < base["trigger_rate"] - args.tolerance:
            print(f"trigger rate {report['trigger_rate']:.0%} is below the base {base['trigger_rate']:.0%}")
            code = 1
        if report["false_trigger_rate"] > base["false_trigger_rate"] + args.tolerance:
            print(f"false-trigger rate {report['false_trigger_rate']:.0%} is above the base "
                  f"{base['false_trigger_rate']:.0%}")
            code = 1
    return code

if __name__ == "__main__":
    sys.exit(main())
