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


def meta_list(meta: dict, key: str) -> list[str]:
    """A metadata value as a list. Values are comma-separated strings (the spec allows only strings)."""
    raw = meta.get(key) or ""
    items = raw if isinstance(raw, list) else str(raw).split(",")
    return [str(x).strip() for x in items if str(x).strip()]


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
