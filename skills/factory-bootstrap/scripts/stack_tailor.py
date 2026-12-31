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
SKIP_DIRS = {"node_modules", "venv", "vendor", "dist", "build", "target", "__pycache__", "site-packages",
             "fixtures", "__fixtures__", "testdata"}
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
    data: object = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            raise UsageError(f"{MANIFEST}: invalid JSON: {e}")
    if not isinstance(data, dict):
        raise UsageError(f"{MANIFEST}: must be a JSON object")
    data.setdefault("version", 1)
    for key in ("include", "exclude"):
        data.setdefault(key, [])
        if not isinstance(data[key], list) or not all(isinstance(n, str) for n in data[key]):
            raise UsageError(f"{MANIFEST}: {key} must be a list of skill names")
    tools = data.get("tools", [])
    if not isinstance(tools, list) or any(t not in TOOL_DIRS for t in tools):
        raise UsageError(f"{MANIFEST}: tools must be a list of {sorted(TOOL_DIRS)}")
    data.setdefault("skills", {})
    skills = data["skills"]
    if not isinstance(skills, dict) or not all(isinstance(r, dict) and isinstance(r.get("source_hash"), str)
                                               for r in skills.values()):
        raise UsageError(f"{MANIFEST}: skills must map each name to {{\"source_hash\": ..., \"evidence\": [...]}}")
    for n in [*data["include"], *data["exclude"], *skills]:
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

    def factory_skill(self, name: str) -> Path:
        return self.factory / "skills" / name

    def source_hash(self, name: str) -> str:
        return tree_hash(self.factory_skill(name))

    def copy_states(self, name: str) -> dict[Path, str]:
        """State of each copy present: recorded (as copied), factory (equals the factory's current
        version), link (a symlink to the factory skill), edited, or foreign (a symlink elsewhere)."""
        rec = self.manifest["skills"].get(name)
        states = {}
        for d in self.dirs:
            path = d / name
            if path.is_symlink():
                ok = path.resolve() == self.factory_skill(name).resolve()
                states[path] = "link" if ok else "foreign"
            elif path.is_dir():
                h = tree_hash(path)
                if rec and h == rec["source_hash"]:
                    states[path] = "recorded"
                elif self.factory_skill(name).is_dir() and h == self.source_hash(name):
                    states[path] = "factory"
                else:
                    states[path] = "edited"
        return states

    def classify(self) -> dict:
        """Drift that apply fixes (missing, stale, unneeded, untracked), plus copies only a person
        can sort out (modified: edited locally, or a symlink elsewhere). Skills the factory does not
        have, and excluded skills the tailoring never copied, are left alone."""
        tracked, excluded = self.manifest["skills"], set(self.manifest["exclude"])
        names = set(self.wanted) | set(tracked)
        for d in self.dirs:
            names |= {c.name for c in d.glob("stack-*")} if d.is_dir() else set()
        out = {"missing": [], "unneeded": [], "stale": [], "modified": [], "untracked": []}
        for name in sorted(names):
            in_factory = (self.factory_skill(name) / "SKILL.md").exists()
            if not NAME_RE.match(name) or not (in_factory or name in tracked):
                continue                                    # a repo's own skill, not the factory's
            if name not in tracked and name in excluded:
                continue                                    # excluded and never copied: hands off
            states = self.copy_states(name)
            if {"edited", "foreign"} & set(states.values()):
                out["modified"].append(name)
            elif name not in self.wanted:
                if states:
                    out["unneeded"].append(name)
            elif name not in tracked or "link" in states.values():
                out["untracked" if states else "missing"].append(name)
            elif states and self.source_hash(name) != tracked[name]["source_hash"]:
                out["stale"].append(name)                    # apply rewrites every folder, empty ones too
            elif len(states) < len(self.dirs):
                out["missing"].append(name)
        return out


def action_text(c: dict) -> str:
    parts = [f"{verb} {', '.join(c[key])}" for key, verb in (
        ("missing", "add"), ("stale", "refresh"), ("unneeded", "remove"), ("untracked", "adopt")) if c[key]]
    texts = ["run stack_tailor.py apply: " + "; ".join(parts)] if parts else []
    if c["modified"]:
        texts.append("ask the user about copies that differ from the factory (edited, or an older factory "
                     "version; send edits to the factory, or delete the copy if unused): " + ", ".join(c["modified"]))
    return "; ".join(texts) or "none"


def cmd_check(st: State) -> tuple[dict, int]:
    c = st.classify()
    drift = bool(c["missing"] or c["unneeded"] or c["stale"] or c["untracked"])
    return {"in_sync": not drift, "wanted": st.wanted, **c, "tools": st.tools, "action": action_text(c)}, int(drift)


def remove_copy(path: Path) -> None:
    if path.is_symlink():
        path.unlink()
    else:
        shutil.rmtree(path)


def copy_skill(src: Path, dest: Path) -> None:
    if os.path.lexists(dest):
        remove_copy(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*HASH_SKIP))


def cmd_apply(st: State, prune: bool, dry: bool) -> tuple[dict, int]:
    c = st.classify()
    tracked = st.manifest["skills"]
    out = {"added": [], "updated": [], "removed": [], "adopted": [], "kept_modified": c["modified"]}
    jobs = [(n, "adopted") for n in c["untracked"]] + [(n, "updated") for n in c["stale"]] \
        + [(n, "added") for n in c["missing"]]
    for name, verb in jobs:
        states = st.copy_states(name)
        for d in st.dirs:
            dest = d / name
            if verb != "added" or dest not in states:      # adopt and refresh rewrite every copy
                if not dry:
                    copy_skill(st.factory_skill(name), dest)
        tracked[name] = {"source_hash": st.source_hash(name), "evidence": st.evidence[name]}
        out[verb].append(name)
    if prune:
        for name in c["unneeded"]:
            for path in st.copy_states(name):
                if not dry:
                    remove_copy(path)
            tracked.pop(name, None)
            out["removed"].append(name)
    for name in list(tracked):
        if name in st.wanted:
            tracked[name]["evidence"] = st.evidence[name]
        elif not st.copy_states(name):
            tracked.pop(name)                                # removed by hand: forget it
    st.manifest.update(version=1, tools=st.tools, skills=dict(sorted(tracked.items())))
    if not dry:
        (st.repo / MANIFEST).write_text(json.dumps(st.manifest, indent=2) + "\n", encoding="utf-8")
    return {**{k: sorted(v) for k, v in out.items()}, "tools": st.tools,
            "manifest": str(st.repo / MANIFEST), "dry_run": dry}, 0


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
