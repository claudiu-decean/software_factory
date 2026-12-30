#!/usr/bin/env python3
"""Measure how reliably each skill triggers, using `claude -p`.

For every evals/<skill>.json, each should_trigger prompt must load that skill, and each
should_not_trigger prompt must not (its `expect` names the skill that should load instead).
Prompts run in a temporary project that holds only the factory skills, with user settings off,
editing and shell tools disallowed, and each run stopped as soon as a skill is loaded.

    python3 scripts/trigger_evals.py                      # all skills
    python3 scripts/trigger_evals.py --skills build-debugging,verify-code-review --jobs 4
    python3 scripts/trigger_evals.py --dry-run            # list the cases, call nothing
    python3 scripts/trigger_evals.py --compare-skills-dir BASE/skills --runs 2

Prints a table (or --json) of the per-skill and overall should-trigger and false-trigger rates.
Exit 0 when the gate passes, 1 when it fails. Without --compare-skills-dir the gate is an overall
should-trigger rate of at least --min-trigger-rate (default 0.8). With it, the gate is that neither
rate is worse than the base skills' by more than --tolerance, and that no skill loses two prompts'
worth of hits. Exit 2 on a usage error, when more than half of the probes errored (timeout, API
error, early exit), or when under 80% of probes can be compared with the base. Each prompt is one model
call per run and side: mind the cost.
Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
SKILLS = ROOT / "skills"
# Tools a trigger probe never needs; nothing may change the probe project or the network.
DISALLOWED = "Bash,Edit,Write,NotebookEdit,WebFetch,WebSearch,Agent,Task"


# Probes run in their own process groups, so Ctrl-C does not reach them; main() kills these.
LIVE: set = set()
STOP = threading.Event()  # set on interrupt, so a probe starting at that moment is killed too
# With fewer comparable probes than this share, a comparison says too little to pass.
MIN_COMPARABLE = 0.8
# A skill that loses this many prompts' worth of hits fails the gate. No skill has enough prompts to
# move the overall rate past the tolerance, even if it stops loading altogether.
SKILL_LOSS_PROMPTS = 2


def load_evals(evals_dir: Path = EVALS) -> dict[str, dict]:
    out = {}
    for path in sorted(evals_dir.glob("*.json")):
        if path.name == "overlaps.json":
            continue
        out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return out


def cases(evals: dict[str, dict]) -> list[dict]:
    out = []
    for skill, data in evals.items():
        for prompt in data.get("should_trigger", []):
            out.append({"skill": skill, "kind": "should", "prompt": prompt, "expect": skill})
        for item in data.get("should_not_trigger", []):
            out.append({"skill": skill, "kind": "should_not", "prompt": item["prompt"],
                        "expect": item.get("expect")})
    return out


def _skill_name(raw) -> str | None:
    if not raw:
        return None
    # "plugin:skill" and "dir/scope:skill" name the same skill as "skill".
    return str(raw).rsplit(":", 1)[-1].strip().lstrip("/") or None


def tool_uses(event: dict) -> list[tuple[str, str | None]]:
    """(tool name, skill name if it is a Skill call) for each tool_use in a stream-json event."""
    if event.get("type") != "assistant":
        return []
    out = []
    for block in (event.get("message") or {}).get("content") or []:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            name = block.get("name", "")
            inp = block.get("input") or {}
            skill = _skill_name(inp.get("skill") or inp.get("command") or inp.get("name")) if name == "Skill" else None
            out.append((name, skill))
    return out


def make_project(skills_dir: Path) -> Path:
    """A throwaway project whose only skills are the factory's, linked under .claude/skills/."""
    proj = Path(tempfile.mkdtemp(prefix="trigger-evals-"))
    target = proj / ".claude/skills"
    target.mkdir(parents=True)
    for d in sorted(p for p in skills_dir.iterdir() if (p / "SKILL.md").is_file()):
        (target / d.name).symlink_to(d.resolve(), target_is_directory=True)
    return proj


def command(claude: str, model: str | None) -> list[str]:
    cmd = [claude, "-p", "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project", "--no-session-persistence",
           "--allowedTools", "Skill", "--disallowedTools", DISALLOWED]
    if model:
        cmd += ["--model", model]
    return cmd


def _kill(proc: subprocess.Popen) -> None:
    """Kill the probe and everything it started, so a child holding stdout cannot hang us."""
    try:
        if hasattr(os, "killpg"):
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError):
        pass


def run_case(case: dict, cmd: list[str], cwd: Path, timeout: int, max_tool_calls: int) -> dict:
    """Run one prompt and return which skill it loaded (or None).

    `error` is set when no skill loaded because the probe failed, not because the model chose none:
    it timed out, returned an error result, or exited by itself with a failure.
    """
    invoked, failure, calls, stopped, finished = None, None, 0, False, False
    timed_out = threading.Event()
    with tempfile.TemporaryFile() as errfile:  # a file, so a chatty CLI never blocks on a full pipe
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=errfile, text=True, start_new_session=True)
        LIVE.add(proc)
        if STOP.is_set():
            _kill(proc)

        def expire():
            timed_out.set()
            _kill(proc)

        timer = threading.Timer(timeout, expire)
        timer.start()
        try:
            try:
                proc.stdin.write(case["prompt"])
                proc.stdin.close()
            except BrokenPipeError:
                failure = "exited before reading the prompt"
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                for name, skill in tool_uses(event):
                    calls += 1
                    if skill:
                        invoked = skill
                        break
                is_result = event.get("type") == "result"
                finished = finished or is_result
                if is_result and event.get("is_error"):
                    failure = str(event.get("result") or event.get("subtype") or "error result")[:300]
                if invoked or calls >= max_tool_calls or is_result:
                    stopped = True
                    break
            if not stopped:
                if proc.wait() != 0:
                    failure = failure or f"exit {proc.returncode}"
                elif not finished:
                    failure = failure or "ended without a result"
        finally:
            timer.cancel()
            if proc.poll() is None:
                _kill(proc)
            proc.wait()
            LIVE.discard(proc)
        if timed_out.is_set() and not stopped:
            failure = f"timed out after {timeout}s"
        error = None
        if invoked is None and failure:
            size = errfile.seek(0, os.SEEK_END)
            errfile.seek(max(0, size - 2000))
            tail = errfile.read().decode("utf-8", "replace").strip()[-300:]
            error = f"{failure}: {tail}" if tail else failure
    return dict(case, invoked=invoked, error=error)


def _rate(hits: int, total: int) -> float | None:
    return hits / total if total else None


def score(results: list[dict]) -> dict:
    """Rates are means over all probes; `misses` and `false` hold one entry per prompt."""
    per: dict[str, dict] = {}
    by_prompt: dict[tuple, list[dict]] = {}
    for r in results:
        per.setdefault(r["skill"], {"should": 0, "triggered": 0, "should_not": 0, "false_triggers": 0,
                                    "misses": [], "false": []})
        if not r.get("error"):  # a failed probe says nothing about the description
            by_prompt.setdefault((r["skill"], r["kind"], r.get("prompt")), []).append(r)
    for (skill, kind, prompt), probes in by_prompt.items():
        s = per[skill]
        hits = sum(r["invoked"] == skill for r in probes)
        if kind == "should":
            s["should"] += len(probes)
            s["triggered"] += hits
            if hits < len(probes):
                other = next(r["invoked"] for r in probes if r["invoked"] != skill)
                s["misses"].append({"prompt": prompt, "invoked": other, "hits": hits, "runs": len(probes)})
        else:
            s["should_not"] += len(probes)
            s["false_triggers"] += hits
            if hits:
                s["false"].append({"prompt": prompt, "expect": probes[0].get("expect"), "hits": hits,
                                   "runs": len(probes)})
    for s in per.values():
        s["trigger_rate"] = _rate(s["triggered"], s["should"])
        s["false_trigger_rate"] = _rate(s["false_triggers"], s["should_not"])
    tot = {k: sum(s[k] for s in per.values()) for k in ("should", "triggered", "should_not", "false_triggers")}
    overall = dict(tot, trigger_rate=_rate(tot["triggered"], tot["should"]),
                   false_trigger_rate=_rate(tot["false_triggers"], tot["should_not"]))
    return {"skills": per, "overall": overall}


RATES = ("trigger_rate", "false_trigger_rate")


def compare(results: list[dict], base: list[dict], new_skills: set, tolerance: float,
            runs: int = 1) -> dict:
    """Score both sides on the same probes. `results[i]` and `base[i]` are one prompt and run.

    New skills have no base rate, and a probe that errored on either side has no counterpart, so
    neither is compared.
    """
    eligible = [(p, b) for p, b in zip(results, base) if p["skill"] not in new_skills]
    pairs = [(p, b) for p, b in eligible if not p.get("error") and not b.get("error")]
    after, before = score([p for p, _ in pairs]), score([b for _, b in pairs])
    out = {key: {"base": before["overall"][key], "pr": after["overall"][key]} for key in RATES}
    for v in out.values():
        v["delta"] = None if v["base"] is None or v["pr"] is None else v["pr"] - v["base"]
    changed, lost = {}, {}
    for name, s in after["skills"].items():
        drop = before["skills"][name]["triggered"] - s["triggered"]
        if drop >= SKILL_LOSS_PROMPTS * runs:
            lost[name] = {"probes": drop, "of": s["should"]}
        diff = {key: [before["skills"][name][key], s[key]] for key in RATES
                if before["skills"][name][key] != s[key]}
        if diff:
            changed[name] = diff
    return dict(out, probes=len(pairs), eligible=len(eligible), lost=lost, tolerance=tolerance, new_skills=sorted(new_skills), skills=changed)


def gate(comparison: dict) -> list[str]:
    """Why the PR's skills trigger worse than the base's; empty when they do not."""
    limit = comparison["tolerance"] + 1e-9  # a change of exactly the tolerance passes
    out = []
    for key, label, worse in (("trigger_rate", "trigger rate fell", -1),
                              ("false_trigger_rate", "false-trigger rate rose", 1)):
        base, pr = comparison[key]["base"], comparison[key]["pr"]
        if base is not None and pr is not None and (pr - base) * worse > limit:
            out.append(f"{label} from {base:.1%} to {pr:.1%} (tolerance {comparison['tolerance']:.1%})")
    for name, v in sorted(comparison.get("lost", {}).items()):
        out.append(f"{name} lost {v['probes']} of its {v['of']} should-trigger probes")
    return out


def _pct(x: float | None) -> str:
    return "  n/a" if x is None else f"{x * 100:4.0f}%"


def table(report: dict) -> str:
    rows = [f"{'skill':32} {'trigger':>8} {'false':>8}"]
    for name, s in sorted(report["skills"].items()):
        rows.append(f"{name:32} {_pct(s['trigger_rate']):>8} {_pct(s['false_trigger_rate']):>8}")
        rows += [f"    miss: {m['prompt']!r} -> {m['invoked'] or 'no skill'}"
                 + (f" (loaded {m['hits']}/{m['runs']})" if m["runs"] > 1 else "") for m in s["misses"]]
        rows += [f"    false: {f['prompt']!r} (expected {f['expect'] or 'no skill'})"
                 + (f" (loaded {f['hits']}/{f['runs']})" if f["runs"] > 1 else "") for f in s["false"]]
    o = report["overall"]
    rows.append(f"{'OVERALL':32} {_pct(o['trigger_rate']):>8} {_pct(o['false_trigger_rate']):>8}"
                f"   ({o['triggered']}/{o['should']} triggered, {o['false_triggers']}/{o['should_not']} false)")
    errors = report.get("errors") or []
    if errors:
        rows.append(f"ERRORS ({len(errors)}), left out of the rates:")
        rows += [f"    {e['skill']}{' (base)' if e.get('side') == 'base' else ''}: {e['prompt']!r}: "
                 f"{' | '.join(e['error'].splitlines())}" for e in errors]
    cmp = report.get("comparison")
    if cmp:
        rows.append(f"VS BASE ({cmp['probes']} comparable probes): " + ", ".join(
            f"{label} {_pct(cmp[key]['base']).strip()} -> {_pct(cmp[key]['pr']).strip()}"
            for key, label in zip(RATES, ("trigger", "false"))))
        for name, diff in sorted(cmp["skills"].items()):
            rows.append(f"    {name}: " + ", ".join(
                f"{'trigger' if key == RATES[0] else 'false'} {_pct(a).strip()} -> {_pct(b).strip()}"
                for key, (a, b) in diff.items()))
        if cmp["new_skills"]:
            rows.append(f"    new, not gated: {', '.join(cmp['new_skills'])}")
    return "\n".join(rows)


def _interrupt(signum, frame):
    raise KeyboardInterrupt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills", help="comma-separated skill names (default: every eval)")
    ap.add_argument("--evals-dir", default=str(EVALS))
    ap.add_argument("--skills-dir", default=str(SKILLS))
    ap.add_argument("--compare-skills-dir",
                    help="also probe these (base) skills, interleaved, and fail on a regression against them")
    ap.add_argument("--tolerance", type=float, default=0.05,
                    help="allowed drop in trigger rate or rise in false-trigger rate against the base")
    ap.add_argument("--claude", default=os.environ.get("CLAUDE_BIN", "claude"), help="claude CLI to run")
    ap.add_argument("--model", default=os.environ.get("TRIGGER_EVAL_MODEL"))
    ap.add_argument("--runs", type=int, default=1, help="probe each prompt this many times")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=180, help="seconds per prompt")
    ap.add_argument("--max-tool-calls", type=int, default=4, help="stop a run after this many non-skill tool calls")
    ap.add_argument("--min-trigger-rate", type=float,
                    help="default: 0.8, or no floor with --compare-skills-dir")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--dry-run", action="store_true", help="list the cases and the command, call nothing")
    args = ap.parse_args(argv)

    evals = load_evals(Path(args.evals_dir))
    if args.skills:
        wanted = {s.strip() for s in args.skills.split(",") if s.strip()}
        unknown = wanted - set(evals)
        if unknown:
            print(f"error: no eval for {sorted(unknown)}", file=sys.stderr)
            return 2
        evals = {k: v for k, v in evals.items() if k in wanted}
    if args.runs < 1:
        print("error: --runs must be at least 1", file=sys.stderr)
        return 2
    if not 0 <= args.tolerance <= 1:
        print("error: --tolerance is a fraction from 0 to 1 (0.05 is 5 points)", file=sys.stderr)
        return 2
    todo = [case for case in cases(evals) for _ in range(args.runs)]
    cmd = command(args.claude, args.model)
    if args.dry_run:
        print(json.dumps({"cases": len(todo) // args.runs, "runs": args.runs, "skills": len(evals), "command": cmd}, separators=(",", ":")))
        return 0
    if not shutil.which(args.claude):
        print(f"error: claude CLI not found ({args.claude}); install Claude Code or pass --claude", file=sys.stderr)
        return 2

    skills_dirs = [Path(args.skills_dir)]
    new_skills: set = set()
    if args.compare_skills_dir:
        base_dir = Path(args.compare_skills_dir)
        if not base_dir.is_dir():
            print(f"error: no skills dir at {base_dir}", file=sys.stderr)
            return 2
        skills_dirs.append(base_dir)
        new_skills = {name for name in evals if not (base_dir / name / "SKILL.md").is_file()}
    floor = args.min_trigger_rate
    if floor is None and not args.compare_skills_dir:
        floor = 0.8

    STOP.clear()
    restore = {}
    for name in ("SIGTERM", "SIGHUP"):
        num = getattr(signal, name, None)
        if num is not None and signal.getsignal(num) == signal.SIG_DFL:  # leave nohup alone
            restore[num] = signal.signal(num, _interrupt)
    projects = [make_project(d) for d in skills_dirs]
    try:
        # One pool, ordered prompt, run, side: model drift then hits both sides alike.
        probes = [(case, side) for case in todo for side in range(len(projects))]
        done = [0]
        lock = threading.Lock()

        def one(case, side):
            r = run_case(case, cmd, projects[side], args.timeout, args.max_tool_calls)
            with lock:
                done[0] += 1
                print(f"[{done[0]}/{len(probes)}] {case['skill']} {case['kind']}"
                      f"{' (base)' if side else ''}: {r['invoked'] or '-'}", file=sys.stderr)
            return r

        pool = ThreadPoolExecutor(max_workers=max(1, args.jobs))
        futures = [pool.submit(one, case, side) for case, side in probes]
        try:
            outcomes = [f.result() for f in futures]
        except KeyboardInterrupt:
            STOP.set()
            for f in futures:
                f.cancel()
            for proc in list(LIVE):
                _kill(proc)
            raise
        finally:
            pool.shutdown()
    finally:
        for proj in projects:
            shutil.rmtree(proj, ignore_errors=True)
        for num, handler in restore.items():
            signal.signal(num, handler)

    sides = [outcomes[i::len(projects)] for i in range(len(projects))]
    results = sides[0]
    report = score(results)
    report["runs"] = args.runs
    if args.compare_skills_dir:
        report["base"] = score([r for r in sides[1] if r["skill"] not in new_skills])
        report["comparison"] = compare(results, sides[1], new_skills, args.tolerance, args.runs)
    report["errors"] = [dict({"skill": r["skill"], "prompt": r["prompt"], "error": r["error"]},
                             **({"side": ("pr", "base")[i]} if args.compare_skills_dir else {}))
                        for i, side in enumerate(sides) for r in side if r["error"]]
    print(json.dumps(report, separators=(",", ":")) if args.json else table(report))

    for i, side in enumerate(sides):
        errors = [r for r in side if r["error"]]
        if len(errors) * 2 > len(side):
            where = " on the base side" if i else ""
            print(f"error: {len(errors)} of {len(side)} probes errored{where}, so the rates mean little; "
                  f"first error: {errors[0]['error']}", file=sys.stderr)
            return 2
    failures = []
    if args.compare_skills_dir:
        if not report["comparison"]["probes"]:
            print("error: no probe can be compared with the base", file=sys.stderr)
            return 2
        probes, eligible = report["comparison"]["probes"], report["comparison"]["eligible"]
        if probes < eligible * MIN_COMPARABLE:
            print(f"error: only {probes} of {eligible} probes can be compared (the rest errored); "
                  f"need {MIN_COMPARABLE:.0%}", file=sys.stderr)
            return 2
        failures = gate(report["comparison"])
    rate = report["overall"]["trigger_rate"]
    if floor is not None and (rate is None or rate < floor):
        failures.append(f"should-trigger rate {_pct(rate).strip()} is below {floor:.0%}")
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # exit 1 means "the gate failed"; a crash of the runner is not that
        traceback.print_exc()
        sys.exit(2)
