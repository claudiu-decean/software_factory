#!/usr/bin/env python3
"""Tailor a repo's stack skills to the stack it actually uses (issue #22).

    stack_tailor.py detect [--project DIR]
    stack_tailor.py check  [--project DIR]
    stack_tailor.py apply  [--project DIR] [--tools auto|claude,agents] [--no-prune] [--dry-run]

detect  which stack-* skills the repo's marker files call for, with the files as evidence
check   compare the wanted set with the repo's copies; exit 0 in sync, 1 on drift
apply   copy missing skills, refresh stale ones, remove unneeded ones it copied (unless
        --no-prune); never touches a copy edited locally

Every command prints one JSON line. The repo records what was copied in .factory-stacks.json
(tools, include, exclude, and per skill its source hash and evidence). Detection rules live in
meta-stack-skill/references/stack-markers.json in the factory. Exit 2 on a usage error.
Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MANIFEST = ".factory-stacks.json"
TOOL_DIRS = {"claude": ".claude/skills", "agents": ".agents/skills"}
NAME_RE = re.compile(r"^stack-[a-z0-9]+(-[a-z0-9]+)*$")
SKIP_DIRS = {"node_modules", "venv", "vendor", "dist", "build", "target", "__pycache__", "site-packages"}
MAX_DEPTH = 4                       # marker files deeper than this are ignored
HASH_SKIP = {"__pycache__", ".DS_Store"}


class UsageError(Exception):
    pass


def load_coverage():
    """stack_coverage.py from the sibling skill, found through symlinks (realpath)."""
    here = Path(os.path.realpath(__file__)).parent
    path = here.parent.parent / "meta-stack-skill" / "scripts" / "stack_coverage.py"
    spec = importlib.util.spec_from_file_location("stack_coverage", path)
    if spec is None or spec.loader is None or not path.exists():
        raise UsageError(f"cannot find {path}; install meta-stack-skill next to factory-bootstrap")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def project_root(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser().resolve()
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(top.stdout.strip()).resolve()
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd().resolve()


def check_name(name: str) -> str:
    if not NAME_RE.match(name):
        raise UsageError(f"invalid skill name {name!r} (expected stack-<lang>[-<framework>])")
    return name


def tree_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if any(part in HASH_SKIP for part in p.relative_to(folder).parts) or not p.is_file():
            continue
        h.update(p.relative_to(folder).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return "sha256:" + h.hexdigest()


def walk_files(repo: Path):
    """Relative paths of regular files up to MAX_DEPTH, skipping hidden, vendored and build folders."""
    for dirpath, dirnames, filenames in os.walk(repo):
        rel_dir = Path(dirpath).relative_to(repo)
        depth = len(rel_dir.parts)
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS
                       and depth < MAX_DEPTH]
        for f in filenames:
            p = Path(dirpath) / f
            if p.is_symlink():
                try:
                    p.resolve().relative_to(repo)
                except ValueError:
                    continue                    # points outside the repo
            yield (rel_dir / f).as_posix()


def dependency_re(pkg: str) -> re.Pattern:
    # whole package name: "torch", "torch>=2", '"torch"'; not torchvision, pytorch-lightning, torch-utils
    return re.compile(r"(?<![\w.-])" + re.escape(pkg) + r"(?![\w-])", re.I)


def detect(repo: Path, table: dict) -> dict[str, list[str]]:
    rules = {k: v for k, v in table.items() if not k.startswith("_")}
    files = list(walk_files(repo))
    found: dict[str, list[str]] = {}
    for skill, rule in rules.items():
        hits = [f for f in files if any(fnmatch.fnmatch(Path(f).name, g) for g in rule.get("files", []))]
        pkg = rule.get("dependency")
        if pkg:
            pat = dependency_re(pkg)
            for f in files:
                if any(fnmatch.fnmatch(Path(f).name, g) for g in rule.get("dependency_files", [])):
                    try:
                        text = (repo / f).read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
                    if pat.search(text):
                        hits.append(f)
        if hits:
            found[skill] = sorted(set(hits))
    for skill in list(found):                   # a framework brings its language
        req = rules[skill].get("requires")
        if req and req not in found:
            found[req] = list(found[skill])
    return dict(sorted(found.items()))


def read_manifest(repo: Path) -> dict:
    path = repo / MANIFEST
    if not path.exists():
        return {"version": 1, "include": [], "exclude": [], "skills": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise UsageError(f"{MANIFEST}: invalid JSON: {e}")
    data.setdefault("include", [])
    data.setdefault("exclude", [])
    data.setdefault("skills", {})
    for n in [*data["include"], *data["exclude"], *data["skills"]]:
        check_name(n)
    return data


def load_table(factory: Path) -> dict:
    path = factory / "skills/meta-stack-skill/references/stack-markers.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise UsageError(f"cannot read {path}: {e}")


class State:
    def __init__(self, repo: Path, factory: Path, tools_arg: str | None = None):
        self.repo, self.factory = repo, factory
        self.table = load_table(factory)
        self.manifest = read_manifest(repo)
        self.detected = detect(repo, self.table)
        self.evidence = dict(self.detected)
        for n in self.manifest["include"]:
            self.evidence.setdefault(n, ["include"])
        for n in list(self.evidence):
            req = self.table.get(n, {}).get("requires")
            if req:
                self.evidence.setdefault(req, list(self.evidence[n]))
        for n in self.manifest["exclude"]:
            self.evidence.pop(n, None)
        unknown = [n for n in self.evidence if not (factory / "skills" / n / "SKILL.md").exists()]
        if unknown:
            raise UsageError(f"no such skill in the factory: {', '.join(sorted(unknown))}")
        self.wanted = sorted(self.evidence)
        self.tools = self.pick_tools(tools_arg)
        self.dirs = [repo / TOOL_DIRS[t] for t in self.tools]

    def pick_tools(self, arg: str | None) -> list[str]:
        if arg and arg != "auto":
            tools = [t.strip() for t in arg.split(",") if t.strip()]
            bad = [t for t in tools if t not in TOOL_DIRS]
            if bad:
                raise UsageError(f"unknown tools {bad}; use {sorted(TOOL_DIRS)}")
            return tools
        if self.manifest.get("tools"):
            return list(self.manifest["tools"])
        present = [t for t, d in TOOL_DIRS.items() if (self.repo / d).is_dir()]
        return present or list(TOOL_DIRS)

    def source_hash(self, name: str) -> str:
        return tree_hash(self.factory / "skills" / name)

    def copies(self, name: str) -> list[Path]:
        return [d / name for d in self.dirs if (d / name).is_dir()]

    def classify(self) -> dict:
        tracked = self.manifest["skills"]
        out = {"missing": [], "unneeded": [], "stale": [], "modified": [], "untracked": []}
        for name in self.wanted:
            have = len(self.copies(name))
            # tracked: every tool folder needs a copy; untracked copies are reported below instead
            if have < len(self.dirs) if name in tracked else have == 0:
                out["missing"].append(name)
        for name, rec in sorted(tracked.items()):
            copies = self.copies(name)
            if any(tree_hash(c) != rec.get("source_hash") for c in copies):
                out["modified"].append(name)
            elif name in self.wanted and copies and self.source_hash(name) != rec.get("source_hash"):
                out["stale"].append(name)
            if name not in self.wanted and copies:
                out["unneeded"].append(name)
        seen = set()
        for d in self.dirs:
            for c in sorted(d.glob("stack-*")) if d.is_dir() else []:
                if c.is_dir() and c.name not in tracked and c.name not in seen:
                    seen.add(c.name)
                    out["untracked"].append(c.name)
        return {k: sorted(set(v)) for k, v in out.items()}


def action_text(c: dict) -> str:
    parts = []
    for key, verb in (("missing", "add"), ("stale", "refresh"), ("unneeded", "remove"), ("untracked", "adopt or review")):
        if c[key]:
            parts.append(f"{verb} {', '.join(c[key])}")
    if not parts:
        return "none" if not c["modified"] else ("modified copies (send fixes to the factory): "
                                                 + ", ".join(c["modified"]))
    return "run stack_tailor.py apply: " + "; ".join(parts)


def cmd_check(st: State) -> tuple[dict, int]:
    c = st.classify()
    drift = bool(c["missing"] or c["unneeded"] or c["stale"] or c["untracked"])
    return {"in_sync": not drift, "wanted": st.wanted, **c, "tools": st.tools, "action": action_text(c)}, int(drift)


def copy_skill(src: Path, dest: Path, dry: bool) -> None:
    if dry:
        return
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*HASH_SKIP))


def cmd_apply(st: State, prune: bool, dry: bool) -> tuple[dict, int]:
    c = st.classify()
    tracked = st.manifest["skills"]
    out = {"added": [], "updated": [], "removed": [], "adopted": [], "kept_modified": list(c["modified"]),
           "kept_untracked": []}
    for name in c["untracked"]:
        src_hash = st.source_hash(name)
        if all(tree_hash(cp) == src_hash for cp in st.copies(name)) and name in st.wanted:
            tracked[name] = {"source_hash": src_hash, "evidence": st.evidence[name]}
            out["adopted"].append(name)
        else:
            out["kept_untracked"].append(name)
    for name in st.wanted:
        if name in c["modified"] or name in out["kept_untracked"]:
            continue
        src = st.factory / "skills" / name
        src_hash = st.source_hash(name)
        stale = name in c["stale"]
        placed = False
        for d in st.dirs:
            if stale or not (d / name).is_dir():
                copy_skill(src, d / name, dry)
                placed = True
        if placed:
            out["updated" if stale else "added"].append(name)
        if placed or name in tracked:
            tracked[name] = {"source_hash": src_hash if placed else tracked[name]["source_hash"],
                             "evidence": st.evidence[name]}
    for name in c["unneeded"]:
        if name in c["modified"] or not prune:
            continue
        for cp in st.copies(name):
            if not dry:
                shutil.rmtree(cp)
        tracked.pop(name, None)
        out["removed"].append(name)
    for name in [n for n in tracked if n not in st.wanted and not st.copies(n)]:
        tracked.pop(name)                     # removed by hand: forget it
    st.manifest.update(version=1, tools=st.tools, skills=dict(sorted(tracked.items())))
    if not dry:
        (st.repo / MANIFEST).write_text(json.dumps(st.manifest, indent=2) + "\n", encoding="utf-8")
    out = {k: sorted(v) for k, v in out.items()}
    return {**out, "tools": st.tools, "manifest": str(st.repo / MANIFEST), "dry_run": dry}, 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("detect", "check", "apply"))
    ap.add_argument("--project", help="repo root (default: the git top level, else the cwd)")
    ap.add_argument("--tools", help="auto (default), or a list of: claude, agents")
    ap.add_argument("--no-prune", action="store_true", help="apply: keep unneeded skills")
    ap.add_argument("--dry-run", action="store_true", help="apply: report, write nothing")
    args = ap.parse_args(argv)
    try:
        cov = load_coverage()
        try:
            factory, _ = cov.find_root()
        except SystemExit as e:
            raise UsageError(str(e))
        repo = project_root(args.project)
        if not repo.is_dir():
            raise UsageError(f"project not found: {repo}")
        if args.command == "detect":
            found = detect(repo, load_table(factory))
            result, code = {"stacks": [{"skill": k, "evidence": v} for k, v in found.items()]}, 0
        else:
            st = State(repo, factory, args.tools)
            result, code = cmd_check(st) if args.command == "check" else cmd_apply(st, not args.no_prune, args.dry_run)
    except UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":")))
    return code


if __name__ == "__main__":
    sys.exit(main())
