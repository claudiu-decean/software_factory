#!/usr/bin/env python3
"""Report whether the software factory covers a language stack and framework.

    stack_coverage.py --stack <lang> [--framework <fw>]

Prints JSON with:
- whether stack-<lang>, stack-<lang>-<fw>, and the scaffold pack exist
- whether those skills are installed (tailored into the repo, or global with --with-stacks)
- where the factory repo is and how it was found
- what to do next

The factory root is the first valid one of:
  1. $SOFTWARE_FACTORY_ROOT
  2. ~/.software-factory/factory-root (written by scripts/install.sh)
  3. the realpath of this script (works through install symlinks)
Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ALIASES = {
    "ts": "typescript-node", "typescript": "typescript-node", "node": "typescript-node",
    "nodejs": "typescript-node", "javascript": "typescript-node", "js": "typescript-node",
    "py": "python", "python3": "python",
    "golang": "go",
    "java": "java-kotlin", "kotlin": "java-kotlin", "jvm": "java-kotlin",
    "c#": "dotnet", "csharp": "dotnet", ".net": "dotnet", "net": "dotnet", "f#": "dotnet", "fsharp": "dotnet",
    "rs": "rust",
}


def slug(raw: str) -> str:
    """Valid skill-name part: lowercase letters, digits, single hyphens ("F#" -> "fsharp")."""
    s = raw.strip().lower().replace(".", "").replace("#", "sharp").replace("+", "plus")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm_stack(raw: str) -> str:
    low = raw.strip().lower()
    if low in ALIASES:
        return ALIASES[low]
    s = slug(low)
    return ALIASES.get(s, s)


def is_factory(p: Path) -> bool:
    return (p / "skills").is_dir() and (p / "scripts" / "validate.py").exists()


def find_root() -> tuple[Path, str]:
    env = os.environ.get("SOFTWARE_FACTORY_ROOT")
    if env and is_factory(Path(env).expanduser()):
        return Path(env).expanduser().resolve(), "env"
    pointer = Path.home() / ".software-factory" / "factory-root"
    if pointer.exists():
        p = Path(pointer.read_text(encoding="utf-8").strip()).expanduser()
        if is_factory(p):
            return p.resolve(), "pointer"
    here = Path(os.path.realpath(__file__)).parent      # <root>/skills/meta-stack-skill/scripts
    cand = here.parent.parent.parent
    if is_factory(cand):
        return cand.resolve(), "script"
    raise SystemExit("error: cannot find the software factory; set SOFTWARE_FACTORY_ROOT")


def install_locations(name: str) -> list[str]:
    """Where the skill is installed: the user's global dirs, or the project (cwd and its parents)."""
    bases = [Path.home()]
    cwd = Path.cwd().resolve()
    bases += [cwd, *cwd.parents]
    found: list[str] = []
    for base in dict.fromkeys(bases):            # de-duplicate, keep order
        for d in (".claude/skills", ".agents/skills"):
            p = base / d / name
            if (p / "SKILL.md").exists() and str(p) not in found:
                found.append(str(p))
    return found


def skill_info(root: Path, name: str) -> dict:
    path = root / "skills" / name
    where = install_locations(name)
    return {"name": name, "exists": (path / "SKILL.md").exists(), "installed": bool(where),
            "installed_at": where, "path": str(path)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stack", required=True, help="language stack, e.g. python, ts, golang, c#")
    ap.add_argument("--framework", help="framework or major library, e.g. fastapi, pytorch, nextjs")
    args = ap.parse_args(argv)
    root, source = find_root()
    stack = norm_stack(args.stack)
    framework = slug(args.framework) if args.framework else None
    lang = skill_info(root, f"stack-{stack}")
    fw = skill_info(root, f"stack-{stack}-{framework}") if framework else None
    pack = root / "skills/factory-new-project/templates/stacks" / stack
    missing = []
    if not lang["exists"]:
        missing.append(lang["name"])
    if fw and not fw["exists"]:
        missing.append(fw["name"])
    if not pack.is_dir():
        missing.append(f"scaffold pack: {stack}")
    reinstall = [s["name"] for s in (lang, fw) if s and s["exists"] and not s["installed"]]
    if missing:
        action = "run the meta-stack-skill skill to add: " + ", ".join(missing)
    elif reinstall:
        # stack skills are tailored into each repo, not installed globally (#22)
        action = ("skills exist but this repo has no copy: run "
                  f"{root}/skills/factory-bootstrap/scripts/stack_tailor.py apply")
    else:
        action = "none"
    print(json.dumps({
        "stack": stack, "framework": framework, "factory_root": str(root), "root_source": source,
        "language_skill": lang, "framework_skill": fw,
        "scaffold_pack": {"exists": pack.is_dir(), "path": str(pack)},
        "missing": missing, "reinstall_needed": reinstall, "action": action,
    }, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
