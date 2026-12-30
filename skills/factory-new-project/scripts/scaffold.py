#!/usr/bin/env python3
"""Scaffold a new project (or retrofit an existing one) from factory templates.

Stdlib only, Python 3.9+. Never overwrites existing files.

Examples:
  scaffold.py --list-stacks
  scaffold.py --dest ../my-api --name my-api --stack python --owner acme --dry-run
  scaffold.py --dest . --stack go --retrofit          # add missing hygiene/CI files only
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
COMMON = TEMPLATES / "common"
STACKS = TEMPLATES / "stacks"
DOCKER_ADDON = TEMPLATES / "addons" / "docker"

# Files inside template dirs that are inputs to the scaffolder, not outputs.
META_FILES = {"stack.json", "gitignore.stack", "gitignore.common"}
NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PLACEHOLDER_RE = re.compile(r"(?<!\$)\{\{([a-z_]+)\}\}")

MIT_TEXT = """MIT License

Copyright (c) {year} {holder}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

APACHE_NOTICE = """Copyright {year} {holder}

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

# TODO(factory): replace this notice with the full license text:
#   curl -sSfL https://www.apache.org/licenses/LICENSE-2.0.txt -o LICENSE
"""

PROPRIETARY_TEXT = """Copyright (c) {year} {holder}. All rights reserved.

This software is proprietary and confidential. Unauthorized copying,
distribution, or use is strictly prohibited.
"""

LICENSES = {
    "MIT": ("MIT", MIT_TEXT),
    "Apache-2.0": ("Apache-2.0", APACHE_NOTICE),
    "proprietary": ("LicenseRef-Proprietary", PROPRIETARY_TEXT),
}


def list_stacks() -> dict[str, dict]:
    stacks = {}
    for d in sorted(STACKS.iterdir()):
        meta = d / "stack.json"
        if d.is_dir() and meta.exists():
            stacks[d.name] = json.loads(meta.read_text())
    return stacks


def render(text: str, variables: dict[str, str]) -> str:
    def sub(m: re.Match) -> str:
        key = m.group(1)
        return variables[key] if key in variables else m.group(0)

    return PLACEHOLDER_RE.sub(sub, text)


def render_path(rel: Path, variables: dict[str, str]) -> Path:
    parts = [
        p.replace("__package__", variables["package"]).replace("__name__", variables["name"])
        for p in rel.parts
    ]
    return Path(*parts)


def is_text(path: Path) -> bool:
    try:
        path.read_bytes().decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


class Plan:
    def __init__(self, dest: Path) -> None:
        self.dest = dest
        self.writes: list[tuple[Path, bytes]] = []
        self.skipped: list[Path] = []
        self.seen: set[Path] = set()

    def add(self, rel: Path, content: bytes) -> None:
        if rel in self.seen:
            # Later layers override earlier layers (stack over common) in the plan.
            self.writes = [(r, c) for r, c in self.writes if r != rel]
            self.skipped = [r for r in self.skipped if r != rel]
        self.seen.add(rel)
        if (self.dest / rel).exists():
            self.skipped.append(rel)
            return
        self.writes.append((rel, content))


def add_tree(plan: Plan, src: Path, variables: dict[str, str], only: str | None = None,
             exclude_dirs: tuple[str, ...] = ()) -> None:
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        if rel.name in META_FILES or (rel.parts and rel.parts[0] in exclude_dirs):
            continue
        if only and (not rel.parts or rel.parts[0] != only):
            continue
        out_rel = render_path(rel, variables)
        data = path.read_bytes()
        if is_text(path):
            data = render(data.decode("utf-8"), variables).encode("utf-8")
        plan.add(out_rel, data)


def build_plan(args: argparse.Namespace, stack_meta: dict) -> tuple[Plan, dict[str, str]]:
    dest = Path(args.dest).resolve()
    today = _dt.date.today()
    spdx, license_tmpl = LICENSES[args.license]
    variables = {
        "name": args.name,
        "package": args.name.replace("-", "_"),
        "description": args.description,
        "owner": args.owner,
        "codeowners": args.codeowners or f"@{args.owner}",
        "stack": args.stack,
        "license": args.license,
        "license_spdx": spdx,
        "year": str(today.year),
        "date": today.isoformat(),
        "codeql_language": stack_meta["codeql_language"],
        "codeql_build_mode": stack_meta["codeql_build_mode"],
        "dependabot_ecosystem": stack_meta["dependabot_ecosystem"],
        "release_type": stack_meta["release_type"],
    }
    plan = Plan(dest)
    stack_dir = STACKS / args.stack

    # 1. common layer
    add_tree(plan, COMMON, variables)
    # 2. stack layer (retrofit: only CI workflows, never app skeleton/manifests)
    if args.retrofit:
        add_tree(plan, stack_dir, variables, only=".github")
    else:
        add_tree(plan, stack_dir, variables, exclude_dirs=("docker",))
    # 3. .gitignore = common + stack
    gi = (COMMON / "gitignore.common").read_text() + "\n" + (stack_dir / "gitignore.stack").read_text()
    plan.add(Path(".gitignore"), gi.encode())
    # 4. LICENSE
    plan.add(Path("LICENSE"), license_tmpl.format(year=today.year, holder=args.owner).encode())
    # 5. docker add-on
    if args.docker:
        add_tree(plan, DOCKER_ADDON, variables)
        dockerfile = stack_dir / "docker" / "Dockerfile"
        plan.add(Path("Dockerfile"), render(dockerfile.read_text(), variables).encode())
        # also track the docker ecosystem in Dependabot
        for i, (rel, content) in enumerate(plan.writes):
            if rel == Path(".github/dependabot.yml"):
                extra = (
                    '  - package-ecosystem: docker\n    directory: "/"\n'
                    "    schedule:\n      interval: weekly\n"
                    '    commit-message:\n      prefix: "chore(deps)"\n'
                )
                plan.writes[i] = (rel, content + extra.encode())
    return plan, variables


def main(argv: list[str] | None = None) -> int:
    stacks = list_stacks()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--list-stacks", action="store_true", help="list available stacks and exit")
    p.add_argument("--dest", help="target directory (created if missing)")
    p.add_argument("--name", help="project name, kebab-case (default: dest folder name)")
    p.add_argument("--description", default="TODO: one-line description")
    p.add_argument("--stack", choices=sorted(stacks))
    p.add_argument("--license", choices=sorted(LICENSES), default="MIT")
    p.add_argument("--owner", default="OWNER", help="GitHub user/org")
    p.add_argument("--codeowners", help='CODEOWNERS entry, e.g. "@org/team" (default: @owner)')
    p.add_argument("--docker", action="store_true", help="add Dockerfile + container CI")
    p.add_argument("--retrofit", action="store_true",
                   help="existing repo: add only missing hygiene/CI files, no app skeleton")
    p.add_argument("--no-git", action="store_true", help="do not run git init")
    p.add_argument("--dry-run", action="store_true", help="print plan, write nothing")
    args = p.parse_args(argv)

    if args.list_stacks:
        for name, meta in stacks.items():
            print(f"{name:16} {meta['description']}")
        return 0
    if not args.dest or not args.stack:
        p.error("--dest and --stack are required")
    dest = Path(args.dest).resolve()
    args.name = args.name or dest.name
    if not NAME_RE.match(args.name):
        p.error(f"--name must be kebab-case (got {args.name!r})")
    if dest.exists() and any(dest.iterdir()) and not args.retrofit:
        print(f"note: {dest} is not empty; existing files will be kept (consider --retrofit)",
              file=sys.stderr)

    plan, variables = build_plan(args, stacks[args.stack])

    print(f"{'DRY RUN: ' if args.dry_run else ''}scaffold {args.name} ({args.stack}) -> {dest}")
    for rel, _ in plan.writes:
        print(f"  + {rel}")
    for rel in plan.skipped:
        print(f"  = {rel} (exists, kept)")

    leftovers = sorted({
        f"{rel}: {{{{{m}}}}}" for rel, c in plan.writes
        for m in PLACEHOLDER_RE.findall(c.decode("utf-8", "ignore"))
    })
    if leftovers:
        print("warning: unresolved placeholders:\n  " + "\n  ".join(leftovers), file=sys.stderr)

    if args.dry_run:
        return 0

    for rel, content in plan.writes:
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
        if out.suffix in {".sh", ".py"} and content.startswith(b"#!"):
            out.chmod(0o755)

    if not args.no_git and not args.retrofit and not (dest / ".git").exists() and shutil.which("git"):
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=dest, check=True)
        print("  git init -b main")

    missing = [t for t in stacks[args.stack].get("required_tools", []) if not shutil.which(t)]
    print(f"\nwrote {len(plan.writes)} files, kept {len(plan.skipped)} existing")
    if missing:
        print(f"toolchain not found on PATH: {', '.join(missing)}. Install before `make setup`.")
    print("next: cd", dest, "&& make setup lint typecheck test build && pre-commit install")
    return 0


if __name__ == "__main__":
    sys.exit(main())
