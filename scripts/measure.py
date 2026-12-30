#!/usr/bin/env python3
"""Measures the factory's context cost (stdlib only).

Reports the always-loaded skill listing (name + description), the largest
skill bodies, and what each agent role preloads. Tokens are estimated at
4 chars per token. Usage: python3 scripts/measure.py [--json]
"""
from __future__ import annotations

import json
import sys

from factory_lib import AGENTS, md_files, read_md, skill_dirs

CHARS_PER_TOKEN = 4


def measure() -> dict:
    skills = {}
    for d in skill_dirs():
        fm, body = read_md(d / "SKILL.md")
        skills[d.name] = {"desc": len(fm.get("description", "")), "body_chars": len(body),
                          "body_lines": body.count("\n")}
    listing = sum(len(n) + v["desc"] for n, v in skills.items())
    agents = {}
    for p in md_files(AGENTS):
        fm, _ = read_md(p)
        pre = fm.get("skills") or []
        pre = pre.split(",") if isinstance(pre, str) else pre
        pre = [s.strip() for s in pre if s.strip()]
        agents[p.stem] = {"preloads": len(pre),
                          "tokens": sum(skills[s]["body_chars"] for s in pre if s in skills) // CHARS_PER_TOKEN}
    return {"skills": len(skills), "listing_chars": listing, "listing_tokens": listing // CHARS_PER_TOKEN,
            "longest_descriptions": sorted(((v["desc"], n) for n, v in skills.items()), reverse=True)[:5],
            "largest_bodies_lines": sorted(((v["body_lines"], n) for n, v in skills.items()), reverse=True)[:5],
            "agent_preload_tokens": agents}


def main() -> int:
    m = measure()
    if "--json" in sys.argv:
        print(json.dumps(m, separators=(",", ":")))
        return 0
    print(f"{m['skills']} skills · listing {m['listing_chars']} chars (~{m['listing_tokens']} tokens)")
    print("longest descriptions:", ", ".join(f"{n} {c}" for c, n in m["longest_descriptions"]))
    print("largest bodies (lines):", ", ".join(f"{n} {c}" for c, n in m["largest_bodies_lines"]))
    print("agent preloads:", ", ".join(f"{a} {v['preloads']}/{v['tokens']}t"
                                       for a, v in sorted(m["agent_preload_tokens"].items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
