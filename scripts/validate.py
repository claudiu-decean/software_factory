#!/usr/bin/env python3
"""Validate the factory's canonical skills, agents, commands, evals and templates.

Exit code 0 when everything passes, 1 otherwise. Stdlib only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factory_lib import (  # noqa: E402
    AGENTS, COMMANDS, EVALS, PHASES, ROOT, SKILLS, SKILL_FIELDS, FrontmatterError,
    md_files, meta_list, read_md, skill_dirs,
)

TRIGGER_RE = re.compile(r"\bUse (when|for)\b")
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
MAX_LINES = 500
# Every tool lists all skill names and descriptions in each session, so the listing
# has a budget: Claude Code truncates past its listing budget, and Codex falls back
# to names only past about 8,000 characters.
# #24: short descriptions route as well as long ones (SkillReducer: ~48% compressible), so aim
# for 140 and stop at 200. Agents and commands are listed every session too.
MAX_DESC = 200
WARN_DESC = 140
SHORT_DESC = {"agent": (120, 160), "command": (60, 90)}   # kind: (aim, max)
MAX_BODY_WORDS = 900
# Agents often preview a long file; a Contents section shows them what else is in it.
REF_TOC_LINES = 100
MAX_LISTING = 8000
MAX_GLOBAL = 5200   # skills + commands of a global install; leaves room for a second pack
OVERLAPS = EVALS / "overlaps.json"
MARKERS = SKILLS / "meta-stack-skill" / "references" / "stack-markers.json"
# A script path in a SKILL.md: relative to the skill folder (scripts/x.py, ../other/scripts/x.py),
# or rooted at a placeholder for the factory checkout (<factory_root>/..., <worktree>/..., <skills-dir>/...).
SCRIPT_PATH_RE = re.compile(r"(?<![\w:/.<>-])((?:<[a-z_-]+>/)?(?:[\w.-]+/)*scripts/[\w-]+\.(?:py|sh))\b")
PLACEHOLDER_ROOTS = {"<factory_root>": ROOT, "<worktree>": ROOT, "<skills-dir>": ROOT / "skills"}
MAX_PRELOAD = 2  # skill bodies an agent role loads on every spawn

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


def script_path_errors(skill_dir: Path, text: str) -> list[str]:
    out: list[str] = []
    for path in sorted(set(SCRIPT_PATH_RE.findall(text))):
        if path.startswith("<"):
            root_ph, rest = path.split("/", 1)
            base = PLACEHOLDER_ROOTS.get(root_ph)
            if base is None:
                out.append(f"script path {path!r}: unknown root {root_ph} "
                           f"(use {', '.join(sorted(PLACEHOLDER_ROOTS))})")
            elif not (base / rest).is_file():
                out.append(f"script path {path!r} does not exist in the factory")
        elif not (skill_dir / path).is_file():
            out.append(f"script path {path!r} does not resolve from the skill folder "
                       "(use scripts/..., ../<skill>/scripts/..., or <factory_root>/...)")
    return out


def metadata_errors(meta: dict) -> list[str]:
    """The Agent Skills spec makes every metadata value a string; write lists as 'a, b'."""
    return [f"metadata.{k} must be a string (write lists as 'a, b')"
            for k, v in meta.items() if not isinstance(v, str)]


# Plain YAML scalars that a real parser reads as a date, number, boolean, or null, not a string.
NON_STRING_RE = re.compile(r"^  ([\w-]+): (\d{4}-\d{2}-\d{2}|[-+]?\d+(\.\d+)?|true|false|yes|no|null|~)\s*$",
                           re.I | re.M)


def yaml_type_errors(text: str) -> list[str]:
    """Our subset parser reads every scalar as a string; real YAML parsers do not."""
    end = text.find("\n---\n", 4)
    return [f"metadata.{m.group(1)} is not a string in YAML; quote it: \"{m.group(2)}\""
            for m in NON_STRING_RE.finditer(text[:end if end != -1 else len(text)])]


def description_errors(desc: str) -> list[str]:
    out: list[str] = []
    if len(desc) > MAX_DESC:
        out.append(f"description is {len(desc)} chars (max {MAX_DESC})")
    if not TRIGGER_RE.search(desc):
        out.append("description must say when to use it ('Use when ...' or 'Use for ...')")
    if "<" in desc or ">" in desc:
        out.append("description must not contain '<' or '>'")
    return out


def description_warnings(name: str, desc: str) -> list[str]:
    if WARN_DESC < len(desc) <= MAX_DESC:
        return [f"description is {len(desc)} chars (aim for {WARN_DESC} or less)"]
    return []


def short_desc_issues(kind: str, desc: str) -> tuple[list[str], list[str]]:
    """(errors, warnings) for an agent or command description."""
    aim, top = SHORT_DESC[kind]
    if len(desc) > top:
        return [f"{kind} description is {len(desc)} chars (max {top})"], []
    if len(desc) > aim:
        return [], [f"{kind} description is {len(desc)} chars (aim for {aim} or less)"]
    return [], []


def not_for_errors(descs: dict[str, str], overlaps: list[dict]) -> list[str]:
    """A 'Not for ...' clause costs listing space; keep it only where evals record a real overlap."""
    paired = {o["owner"] for o in overlaps} | {o["other"] for o in overlaps}
    return [f"{n}: 'Not for' clause, but the skill is in no evals/overlaps.json pair; drop it"
            for n, d in sorted(descs.items()) if re.search(r"\bnot for\b", d, re.I) and n not in paired]


def body_warnings(body: str) -> list[str]:
    words = len(body.split())
    if words > MAX_BODY_WORDS:
        return [f"body is {words} words (aim for {MAX_BODY_WORDS}); move rarely needed detail into references/"]
    return []


def reference_errors(text: str) -> list[str]:
    if len(text.splitlines()) > REF_TOC_LINES and not re.search(r"^## Contents\s*$", text, flags=re.M):
        return [f"over {REF_TOC_LINES} lines: add a '## Contents' section near the top"]
    return []


def listing_totals(descs: dict[str, str], commands: "dict[str, str] | None" = None) -> dict[str, int]:
    """Stack skills are tailored per repo (#22): a global install lists every other skill plus the
    commands (they share Claude Code's listing, #24); the worst repo (every stack) adds all stacks."""
    size = {name: len(name) + len(desc) for name, desc in descs.items()}
    cmds = sum(len(n) + len(d) for n, d in (commands or {}).items())
    glob = sum(v for n, v in size.items() if not n.startswith("stack-")) + cmds
    return {"global": glob, "worst_project": glob + sum(v for n, v in size.items() if n.startswith("stack-")),
            "commands": cmds}


def listing_errors(descs: dict[str, str], commands: "dict[str, str] | None" = None) -> list[str]:
    totals = listing_totals(descs, commands)
    out = []
    if totals["global"] > MAX_GLOBAL:
        out.append(f"global listing (skills and commands) is {totals['global']} chars (max {MAX_GLOBAL})")
    if totals["worst_project"] > MAX_LISTING:
        out.append(f"worst project listing (every stack skill tailored in) is {totals['worst_project']} chars"
                   f" (max {MAX_LISTING})")
    return out


def load_overlaps() -> list[dict]:
    return json.loads(OVERLAPS.read_text(encoding="utf-8"))["overlaps"]


def _claims(desc: str, phrase: str) -> bool:
    """True if desc uses phrase outside its closing 'Not for ...' clause.

    Hyphens count as word characters, so 'spec' does not match 'requirements-spec'.
    """
    claim = desc.split("Not for", 1)[0]
    return re.search(rf"(?<![\w-]){re.escape(phrase)}(?![\w-])", claim, flags=re.I) is not None


def overlap_errors(descs: dict[str, str], overlaps: list[dict]) -> list[str]:
    """Each overlapping trigger phrase is claimed by exactly one skill."""
    out: list[str] = []
    for o in overlaps:
        phrase, owner, other = o["phrase"], o["owner"], o["other"]
        for name in (owner, other):
            if name not in descs:
                out.append(f"overlap {phrase!r} names unknown skill {name!r}")
        if owner in descs and not _claims(descs[owner], phrase):
            out.append(f"{owner}: must claim overlapping trigger {phrase!r}")
        for name, desc in descs.items():
            if name != owner and _claims(desc, phrase):
                out.append(f"{name}: trigger {phrase!r} belongs to {owner}; drop it or move it into 'Not for'")
        other_desc = descs.get(other, "")
        if other in descs and not ("Not for" in other_desc and f"(use {owner}" in other_desc.split("Not for", 1)[1]):
            out.append(f"{other}: must say 'Not for ... (use {owner})' for {phrase!r}")
    return out


def eval_errors(name: str, data: dict, skills: set[str]) -> list[str]:
    """Shape of evals/<skill>.json, which scripts/trigger_evals.py runs."""
    out: list[str] = []
    if data.get("skill") != name:
        out.append(f"'skill' must name {name!r}")
    should = data.get("should_trigger") or []
    if len(should) < 3 or not all(isinstance(p, str) and p.strip() for p in should):
        out.append("should_trigger needs at least 3 prompts")
    negatives = data.get("should_not_trigger") or []
    near = 0
    for item in negatives:
        if not isinstance(item, dict) or not str(item.get("prompt", "")).strip():
            out.append("each should_not_trigger item needs a 'prompt'")
            continue
        expect = item.get("expect")
        if expect == name:
            out.append(f"should_not_trigger 'expect' must name another skill, not {name!r}")
        elif expect is not None and expect not in skills:
            out.append(f"should_not_trigger expects unknown skill {expect!r}")
        elif expect:
            near += 1
    if not near:
        out.append("should_not_trigger needs a near-miss: a prompt whose 'expect' names the skill that "
                   "should load instead")
    if not data.get("expected_behavior"):
        out.append("expected_behavior needs at least one check")
    return out


def overlap_eval_errors(evals: dict[str, dict], overlaps: list[dict]) -> list[str]:
    """Each overlap pair is tested from both sides as a near-miss."""
    out: list[str] = []
    for o in overlaps:
        for skill, other in ((o["owner"], o["other"]), (o["other"], o["owner"])):
            expects = {i.get("expect") for i in evals.get(skill, {}).get("should_not_trigger", [])
                       if isinstance(i, dict)}
            if other not in expects:
                out.append(f"evals/{skill}.json: add a near-miss for {o['phrase']!r} that expects {other}")
    return out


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
    sources = meta_list(meta.get("sources"))
    if not sources:
        out.append("metadata.sources must list official doc URLs ('https://a, https://b')")
    else:
        bad = [s for s in sources if not str(s).startswith("https://")]
        if bad:
            out.append(f"metadata.sources must be https URLs: {bad}")
    if not DATE_RE.match(str(meta.get("verified", ""))):
        out.append("metadata.verified must be the date the sources were checked (YYYY-MM-DD)")
    return out


def marker_errors(stack_skills: set[str], table: dict) -> list[str]:
    """stack-markers.json must have exactly one detection entry per stack-* skill (issue #22)."""
    entries = {k: v for k, v in table.items() if not k.startswith("_")}
    out = [f"{s}: no entry in stack-markers.json (stack_tailor.py could never detect it)"
           for s in sorted(stack_skills - set(entries))]
    for name, e in sorted(entries.items()):
        if name not in stack_skills:
            out.append(f"stack-markers.json: {name} has no skill skills/{name}")
        req = e.get("requires")
        if req and req not in stack_skills:
            out.append(f"stack-markers.json: {name} requires unknown skill {req}")
        if not e.get("files") and not (e.get("dependency") and e.get("dependency_files")):
            out.append(f"stack-markers.json: {name} needs files, or dependency with dependency_files")
    return out


def validate_skills() -> set[str]:
    names = {d.name for d in skill_dirs()}
    descs: dict[str, str] = {}
    evals: dict[str, dict] = {}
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
        for e in description_errors(desc) if desc else []:
            err(skill_md, e)
        for w in description_warnings(d.name, desc):
            warn(skill_md, w)
        descs[d.name] = desc
        meta = fm.get("metadata", {})
        if not isinstance(meta, dict):
            err(skill_md, "metadata must be a mapping")
            meta = {}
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
        for w in body_warnings(body):
            warn(skill_md, w)
        for e in metadata_errors(meta) + yaml_type_errors(skill_md.read_text(encoding="utf-8")):
            err(skill_md, e)
        for nxt in meta_list(meta.get("next")):
            if nxt not in names:
                err(skill_md, f"metadata.next references unknown skill {nxt!r}")
        lines = skill_md.read_text(encoding="utf-8").count("\n") + 1
        if lines > MAX_LINES:
            err(skill_md, f"{lines} lines (max {MAX_LINES}); move detail into references/")
        if "definition of done" not in body.lower():
            err(skill_md, "missing a 'Definition of done' section")
        for md in d.rglob("*.md"):
            if md != skill_md and md.name == "SKILL.md":
                err(md, "nested SKILL.md would be discovered as a separate skill; rename it")
        check_links(skill_md)
        for e in script_path_errors(d, skill_md.read_text(encoding="utf-8")):
            err(skill_md, e)
        for ref in (d / "references").rglob("*.md") if (d / "references").exists() else []:
            check_links(ref)
            for e in reference_errors(ref.read_text(encoding="utf-8")):
                err(ref, e)
        eval_json = EVALS / f"{d.name}.json"
        if not eval_json.exists():
            err(skill_md, f"missing eval evals/{d.name}.json")
        else:
            try:
                evals[d.name] = json.loads(eval_json.read_text(encoding="utf-8"))
            except ValueError as e:
                err(eval_json, f"invalid JSON: {e}")
            else:
                for e in eval_errors(d.name, evals[d.name], names):
                    err(eval_json, e)
    for e in listing_errors(descs, front_descs(COMMANDS)):
        err(SKILLS, e)
    for e in not_for_errors(descs, load_overlaps()):
        err(SKILLS / e.split(":", 1)[0] / "SKILL.md", e.split(": ", 1)[1])
    try:
        table = json.loads(MARKERS.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        err(MARKERS, f"cannot read: {e}")
    else:
        for e in marker_errors({n for n in names if n.startswith("stack-")}, table):
            err(MARKERS, e)
    for e in overlap_errors(descs, load_overlaps()):
        err(OVERLAPS, e)
    for e in overlap_eval_errors(evals, load_overlaps()):
        err(EVALS, e)
    for stray in sorted(EVALS.glob("*.json")):
        if stray != OVERLAPS and stray.stem not in names:
            err(stray, "eval for an unknown skill")
    return names


def agent_errors(fm: dict, skills: set[str]) -> list[str]:
    """Frontmatter rules for agents/*.md. `skills` are preloaded on every spawn, so keep them few."""
    out: list[str] = []
    if not fm.get("description"):
        out.append("description is required")
    if fm.get("access") not in ("read-only", "read-write"):
        out.append("access must be read-only or read-write")
    preload = fm.get("skills", []) or []
    on_demand = fm.get("skills_on_demand", []) or []
    if len(preload) > MAX_PRELOAD:
        out.append(f"preloads {len(preload)} skills (at most {MAX_PRELOAD}); "
                   "move the rest to skills_on_demand")
    for s in list(preload) + list(on_demand):
        if s not in skills:
            out.append(f"unknown skill {s!r}")
    both = sorted(set(preload) & set(on_demand))
    if both:
        out.append(f"skills listed in both skills and skills_on_demand: {both}")
    return out


def skill_descs() -> dict[str, str]:
    """name -> description of every readable SKILL.md (broken ones are reported by validate_skills)."""
    out = {}
    for d in skill_dirs():
        try:
            out[d.name] = str(read_md(d / "SKILL.md")[0].get("description", ""))
        except (OSError, FrontmatterError):
            continue
    return out


def front_descs(folder: Path) -> dict[str, str]:
    """name -> description of the agents or commands in a folder (unreadable files are skipped)."""
    out = {}
    for md in md_files(folder):
        try:
            out[md.stem] = str(read_md(md)[0].get("description", ""))
        except FrontmatterError:
            continue
    return out


def check_short_desc(kind: str, md: Path, desc: str) -> None:
    errs, warns = short_desc_issues(kind, desc)
    for e in errs:
        err(md, e)
    for w in warns:
        warn(md, w)


def validate_agents(skills: set[str]) -> None:
    for md in md_files(AGENTS):
        try:
            fm, body = read_md(md)
        except FrontmatterError as e:
            err(md, f"frontmatter: {e}")
            continue
        if fm.get("name") != md.stem:
            err(md, "name must equal file name")
        check_short_desc("agent", md, str(fm.get("description", "")))
        for e in agent_errors(fm, skills):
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
        check_short_desc("command", md, str(fm.get("description", "")))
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
    totals = listing_totals(skill_descs(), front_descs(COMMANDS))
    agents = sum(len(n) + len(d) for n, d in front_descs(AGENTS).items())
    print(f"listing: global {totals['global']} chars incl. {totals['commands']} of commands (max {MAX_GLOBAL}), "
          f"worst project {totals['worst_project']} (max {MAX_LISTING}); agents {agents}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
