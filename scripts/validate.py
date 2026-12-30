#!/usr/bin/env python3
"""Validate the factory's canonical skills, agents, commands, evals and templates.

Exit code 0 when everything passes, 1 otherwise. Stdlib only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import json  # noqa: E402

from factory_lib import (  # noqa: E402
    AGENTS, COMMANDS, EVALS, PHASES, ROOT, SKILL_FIELDS, FrontmatterError,
    md_files, meta_list, read_md, skill_dirs,
)

TRIGGER_RE = re.compile(r"\buse (when|for|before|after|during)\b", re.I)
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SCAFFOLD_VARS = {
    "name", "package", "description", "owner", "codeowners", "stack", "license",
    "license_spdx", "year", "date", "codeql_language", "codeql_build_mode",
    "dependabot_ecosystem", "release_type",
}
PLACEHOLDER_RE = re.compile(r"(?<!\$)\{\{([a-z_]+)\}\}")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Every stack-* skill uses the same section shape, so agents know where to look.
STACK_SECTIONS = (
    "Toolchain", "Project layout", "Lint, format, and types", "Unit tests", "Integration tests",
    "Security", "Dependencies", "Packaging, Docker, and CI", "Observability", "Common mistakes",
    "Definition of done",
)
FRAMEWORK_SECTIONS = ("When to use / when not", "Testing", "Security", "Common mistakes", "Definition of done")
MAX_LINES = 500          # hard limit (agentskills.io)
WARN_BODY_LINES = 300    # SKILL.md bodies load whole on activation: move detail into references/
DESC_WARN, DESC_ERROR, STACK_DESC_WARN = 350, 500, 250
LISTING_WARN = 8000      # total name + description chars, loaded into every session
MAX_PRELOADS = 2         # skill bodies an agent role injects at spawn
REF_TOC_LINES = 100
# Script mentions: scripts/x (own skill), ../<skill>/scripts/x (sibling), <factory_root>/... (the factory
# clone, for meta-* skills), <worktree>/... (a factory worktree), <skills-dir>/<skill>/scripts/x
# (the installed skills folder).
SCRIPT_RE = re.compile(r"(?<![\w$./>-])((?:<[a-z_-]+>/|\.\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(?:py|sh))\b")

errors: list[str] = []
warnings: list[str] = []


def err(path: Path, msg: str) -> None:
    errors.append(f"{path.relative_to(ROOT)}: {msg}")


def warn(path: Path, msg: str) -> None:
    warnings.append(f"{path.relative_to(ROOT)}: {msg}")


def check_links(md: Path) -> None:
    text = md.read_text(encoding="utf-8")
    # ignore fenced code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for target in LINK_RE.findall(text):
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        path = target.split("#", 1)[0]
        if path and not (md.parent / path).exists():
            err(md, f"broken relative link: {target}")


def description_problems(name: str, desc: str) -> tuple[list[str], list[str]]:
    """(errors, warnings) for one skill description."""
    errs: list[str] = []
    warns: list[str] = []
    if not TRIGGER_RE.search(desc):
        errs.append("description must say when to use it ('Use when ...' or 'Use for ...')")
    if "<" in desc or ">" in desc:
        errs.append("description must not contain '<' or '>' (some tools treat them as markup)")
    n = len(desc)
    limit = STACK_DESC_WARN if name.startswith("stack-") else DESC_WARN
    if n > DESC_ERROR:
        errs.append(f"description is {n} chars (max {DESC_ERROR}); move content lists into the body")
    elif n > limit:
        warns.append(f"description is {n} chars (aim for {limit} or less)")
    return errs, warns


def script_path_errors(skill_dir: Path, text: str, root: Path = ROOT) -> list[str]:
    out = []
    for m in SCRIPT_RE.finditer(text):
        token = m.group(1)
        if "/scripts/" not in "/" + token:
            continue
        if token.startswith(("<factory_root>/", "<worktree>/")):
            target = root / token.split("/", 1)[1]
        elif token.startswith("<skills-dir>/"):
            target = root / "skills" / token[len("<skills-dir>/"):]
        elif token.startswith("scripts/") or token.startswith("../"):
            target = skill_dir / token
        else:
            out.append(f"ambiguous script path {token!r}: use scripts/..., ../<skill>/scripts/..., "
                       "or <factory_root>/...")
            continue
        if not target.exists():
            out.append(f"script path {token!r} does not resolve from {skill_dir.name}/")
    return sorted(set(out))


def reference_needs_toc(text: str) -> bool:
    if text.count("\n") <= REF_TOC_LINES:
        return False
    return not re.search(r"^#{2,3} (Contents|Table of contents)\b", text, flags=re.M | re.I)


def metadata_type_errors(meta: dict) -> list[str]:
    return [f"metadata.{k} must be a string (comma-separate lists)" for k, v in meta.items()
            if not isinstance(v, str)]


def eval_errors(skill: str, data: dict) -> list[str]:
    out = []
    if data.get("skill_name") != skill:
        out.append(f"skill_name must be {skill!r}")
    qs = data.get("trigger_queries") or []
    if not all(isinstance(q, dict) and q.get("query") and isinstance(q.get("should_trigger"), bool) for q in qs):
        out.append("each trigger_queries item needs a query and a boolean should_trigger")
    if sum(1 for q in qs if q.get("should_trigger") is True) < 3:
        out.append("needs at least 3 should_trigger: true queries")
    if not skill == "factory-workflow" and not any(q.get("should_trigger") is False for q in qs):
        out.append("needs at least 1 should_trigger: false (near-miss) query")
    return out


def preload_errors(skills: list) -> list[str]:
    if len(skills) > MAX_PRELOADS:
        return [f"preloads {len(skills)} skills (max {MAX_PRELOADS}); list the others to load on demand"]
    return []


def stack_meta_errors(name: str, meta: dict) -> list[str]:
    """Rules for stack-<lang> and stack-<lang>-<framework> skills."""
    out: list[str] = []
    stack = meta.get("stack")
    framework = meta.get("framework")
    if not stack:
        out.append("metadata.stack is required for stack-* skills")
    else:
        want = f"stack-{stack}-{framework}" if framework else f"stack-{stack}"
        if name != want:
            if not framework and name.startswith(f"stack-{stack}-"):
                out.append(f"framework skill {name!r} needs metadata.framework")
            else:
                out.append(f"name must be {want!r} for stack={stack!r} framework={framework!r}")
    sources = meta_list(meta, "sources")
    if not sources:
        out.append("metadata.sources must be a non-empty list of official doc URLs")
    else:
        bad = [s for s in sources if not str(s).startswith("https://")]
        if bad:
            out.append(f"metadata.sources must be https URLs: {bad}")
    if not DATE_RE.match(str(meta.get("verified", ""))):
        out.append("metadata.verified must be the date the sources were checked (YYYY-MM-DD)")
    return out


def validate_skills() -> set[str]:
    names = {d.name for d in skill_dirs()}
    listing = 0
    for d in skill_dirs():
        skill_md = d / "SKILL.md"
        if not skill_md.exists():
            err(d, "missing SKILL.md")
            continue
        try:
            fm, body = read_md(skill_md)
        except FrontmatterError as e:
            err(skill_md, f"frontmatter: {e}")
            continue
        extra = set(fm) - SKILL_FIELDS
        if extra:
            err(skill_md, f"non-standard frontmatter fields {sorted(extra)} (put custom keys under metadata)")
        name = fm.get("name", "")
        if name != d.name:
            err(skill_md, f"name {name!r} must equal folder name {d.name!r}")
        if not NAME_RE.match(d.name) or len(d.name) > 64:
            err(skill_md, "name must be lowercase-hyphenated, <= 64 chars")
        desc = fm.get("description", "")
        if not desc:
            err(skill_md, "description is required")
        else:
            listing += len(d.name) + len(desc)
            d_errs, d_warns = description_problems(d.name, desc)
            for e in d_errs:
                err(skill_md, e)
            for w in d_warns:
                warn(skill_md, w)
        meta = fm.get("metadata", {})
        if not isinstance(meta, dict):
            err(skill_md, "metadata must be a mapping")
            meta = {}
        for e in metadata_type_errors(meta):
            err(skill_md, e)
        phase = meta.get("phase")
        if phase not in PHASES:
            err(skill_md, f"metadata.phase must be one of {PHASES}")
        elif not d.name.startswith(phase + "-"):
            err(skill_md, f"folder must be prefixed with its phase '{phase}-'")
        if not meta.get("version"):
            err(skill_md, "metadata.version is required")
        if phase == "stack":
            for e in stack_meta_errors(d.name, meta):
                err(skill_md, e)
            sections = FRAMEWORK_SECTIONS if meta.get("framework") else STACK_SECTIONS
            heads = {h.strip() for h in re.findall(r"^## (.+)$", body, flags=re.M)}
            for s in sections:
                if s not in heads:
                    err(skill_md, f"stack skill missing section '## {s}'")
        for nxt in meta_list(meta, "next"):
            if nxt not in names:
                err(skill_md, f"metadata.next references unknown skill {nxt!r}")
        lines = skill_md.read_text(encoding="utf-8").count("\n") + 1
        if lines > MAX_LINES:
            err(skill_md, f"{lines} lines (max {MAX_LINES}); move detail into references/")
        elif body.count("\n") > WARN_BODY_LINES:
            warn(skill_md, f"body is {body.count(chr(10))} lines (aim for {WARN_BODY_LINES}); move detail into references/")
        for e in script_path_errors(d, body):
            err(skill_md, e)
        if "definition of done" not in body.lower():
            err(skill_md, "missing a 'Definition of done' section")
        for md in d.rglob("*.md"):
            if md != skill_md and md.name == "SKILL.md":
                err(md, "nested SKILL.md would be discovered as a separate skill; rename it")
        check_links(skill_md)
        for ref in (d / "references").rglob("*.md") if (d / "references").exists() else []:
            check_links(ref)
            ref_text = ref.read_text(encoding="utf-8")
            if reference_needs_toc(ref_text):
                err(ref, f"over {REF_TOC_LINES} lines: add a '## Contents' section near the top")
            for e in script_path_errors(d, ref_text):
                err(ref, e)
        ev = EVALS / f"{d.name}.json"
        if not ev.exists():
            err(skill_md, f"missing eval evals/{d.name}.json")
        else:
            try:
                for e in eval_errors(d.name, json.loads(ev.read_text(encoding="utf-8"))):
                    err(ev, e)
            except ValueError as e:
                err(ev, f"invalid JSON: {e}")
    if listing > LISTING_WARN:
        warnings.append(f"skill listing is {listing} chars (aim for {LISTING_WARN}); every session loads it")
    return names


def validate_agents(skills: set[str]) -> None:
    for md in md_files(AGENTS):
        try:
            fm, body = read_md(md)
        except FrontmatterError as e:
            err(md, f"frontmatter: {e}")
            continue
        if fm.get("name") != md.stem:
            err(md, "name must equal file name")
        if not fm.get("description"):
            err(md, "description is required")
        if fm.get("access") not in ("read-only", "read-write"):
            err(md, "access must be read-only or read-write")
        pre = fm.get("skills", []) or []
        for s in pre + (fm.get("load_on_demand", []) or []):
            if s not in skills:
                err(md, f"unknown skill {s!r}")
        for e in preload_errors(pre):
            err(md, e)
        if not body.strip():
            err(md, "empty role prompt")


def validate_commands(skills: set[str]) -> None:
    for md in md_files(COMMANDS):
        try:
            fm, body = read_md(md)
        except FrontmatterError as e:
            err(md, f"frontmatter: {e}")
            continue
        if not fm.get("description"):
            err(md, "description is required")
        if "$ARGUMENTS" not in body:
            warn(md, "body does not use $ARGUMENTS")
        if not any(s in body for s in skills):
            err(md, "command should invoke at least one factory skill by name")


def validate_templates() -> None:
    tdir = ROOT / "skills" / "factory-new-project" / "templates"
    if not tdir.exists():
        return
    for f in tdir.rglob("*"):
        if not f.is_file():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for var in PLACEHOLDER_RE.findall(text):
            if var not in SCAFFOLD_VARS:
                err(f, f"unknown scaffold placeholder {{{{{var}}}}}")
    for stack in (tdir / "stacks").iterdir():
        if not stack.is_dir():
            continue
        for required in ("stack.json", "Makefile", "gitignore.stack", ".github/workflows/ci.yml",
                         "docker/Dockerfile"):
            if not (stack / required).exists():
                err(stack, f"stack missing {required}")
        skill = ROOT / "skills" / f"stack-{stack.name}"
        if not (skill / "SKILL.md").exists():
            err(stack, f"scaffold pack has no detailed stack skill skills/stack-{stack.name}/SKILL.md")
        mk = (stack / "Makefile").read_text() if (stack / "Makefile").exists() else ""
        for target in ("setup", "lint", "format", "typecheck", "test", "build", "audit"):
            if not re.search(rf"^{target}:", mk, flags=re.M):
                err(stack / "Makefile", f"missing uniform target '{target}'")


def main() -> int:
    skills = validate_skills()
    validate_agents(skills)
    validate_commands(skills)
    validate_templates()
    for e in errors:
        print(f"ERROR {e}")
    for w in warnings:
        print(f"WARN  {w}")
    print(f"\n{len(skills)} skills, {len(md_files(AGENTS))} agents, {len(md_files(COMMANDS))} commands: "
          f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
