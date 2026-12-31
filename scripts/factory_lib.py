"""Shared helpers for the software factory scripts (stdlib only, Python 3.9+).

The canonical frontmatter uses a deliberately small YAML subset so that it can be
parsed without dependencies and stays portable across agent tools:

    key: scalar
    key: "quoted scalar"
    key: [a, b, c]
    key: >-              # folded block (lines joined with spaces)
      text ...
    metadata:            # one level of nesting
      sub: scalar | [list]
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
AGENTS = ROOT / "agents"
COMMANDS = ROOT / "commands"
EVALS = ROOT / "evals"
DIST = ROOT / "dist"

PHASES = ("factory", "define", "build", "verify", "ship", "ops", "stack", "meta")
SKILL_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


class FrontmatterError(ValueError):
    pass


def _scalar(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        return [x.strip().strip("'\"") for x in inner.split(",") if x.strip()] if inner else []
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    if ": " in raw or raw.endswith(":") or " #" in raw or (raw and raw[0] in "{}&*!|>%@`"):
        raise FrontmatterError(f"value must be quoted to be valid YAML: {raw!r}")
    return raw


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter dict, body). Raises FrontmatterError."""
    if not text.startswith("---\n"):
        raise FrontmatterError("missing opening '---' frontmatter line")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise FrontmatterError("missing closing '---' frontmatter line")
    lines = text[4:end].split("\n")
    body = text[end + 5:]
    data: dict = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line.startswith(" "):
            raise FrontmatterError(f"unexpected indentation: {line!r}")
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            raise FrontmatterError(f"cannot parse line: {line!r}")
        key, rest = m.group(1), m.group(2)
        i += 1
        if rest in (">-", ">", "|", "|-"):
            block = []
            while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            joiner = " " if rest.startswith(">") else "\n"
            data[key] = joiner.join(b for b in block if b) if joiner == " " else "\n".join(block).strip()
        elif rest == "":
            sub: dict = {}
            while i < len(lines) and lines[i].startswith("  "):
                sm = re.match(r"^\s+([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
                if not sm:
                    raise FrontmatterError(f"cannot parse nested line: {lines[i]!r}")
                sub[sm.group(1)] = _scalar(sm.group(2))
                i += 1
            data[key] = sub
        else:
            data[key] = _scalar(rest)
    return data, body


def read_md(path: Path) -> tuple[dict, str]:
    return parse_frontmatter(path.read_text(encoding="utf-8"))


def skill_dirs() -> list[Path]:
    return sorted(p for p in SKILLS.iterdir() if p.is_dir() and not p.name.startswith("."))


def md_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.md") if not p.name.startswith("_"))


def yaml_str(value: str) -> str:
    """Quote a string safely for YAML (double-quoted style)."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def toml_multiline(value: str) -> str:
    # Literal multi-line string: no escapes processed; must not contain '''.
    if "'''" in value:
        return '"""\n' + value.replace("\\", "\\\\").replace('"""', '\\"\\"\\"') + '"""'
    return "'''\n" + value + "'''"


def meta_list(value) -> list[str]:
    """Read a list-like metadata value. The spec makes metadata values strings, so lists are
    written comma-separated ("a, b"); a legacy YAML list is accepted too."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [v.strip() for v in str(value).split(",") if v.strip()]


def _listed_desc(path: Path) -> str:
    """Description (plus Claude Code's when_to_use) of any pack's SKILL.md or command; '' if unreadable."""
    try:
        fm, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, FrontmatterError):
        return ""
    return " ".join(str(fm.get(k, "")) for k in ("description", "when_to_use")).strip()


def installed_listing(*bases: Path) -> int:
    """Characters of names plus descriptions Claude Code lists from <base>/.claude for every pack
    installed there (skills and commands share the listing budget, #24). A name found under several
    bases (user and project) is counted once."""
    seen: dict[str, int] = {}
    for base in bases:
        claude = Path(base) / ".claude"
        entries = [(f"skill:{p.parent.name}", p) for p in sorted(claude.glob("skills/*/SKILL.md"))]
        entries += [(f"command:{p.stem}", p) for p in sorted(claude.glob("commands/*.md"))]
        for key, path in entries:
            seen.setdefault(key, len(key.split(":", 1)[1]) + len(_listed_desc(path)))
    return sum(seen.values())
