#!/usr/bin/env python3
"""Pin GitHub Actions `uses:` references to full commit SHAs (supply-chain hardening).

  pin_actions.py [--check] [--upgrade] <workflow files or directories>...

For each `uses: owner/repo[/path]@ref` that is not already a 40-char SHA:
  - `@v4` (major only)  -> highest v4.x.y tag
  - `@v4.2.1` (exact)   -> that tag
  - `--upgrade`         -> highest semver tag overall (may cross majors: review inputs!)
and rewrites it as `@<sha> # <tag>`. Already-pinned lines are left alone unless --upgrade.
Resolves tags with `git ls-remote` (no API token needed). Stdlib only.
--check exits 1 if any reference is unpinned (use in CI).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

USES_RE = re.compile(
    r"^(?P<pre>\s*-?\s*uses:\s*)(?P<q>['\"]?)(?P<action>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[^@\s'\"]+)?)"
    r"@(?P<ref>[^\s'\"#]+)(?P=q)(?P<post>.*)$"
)
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SEMVER_RE = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?$")


def semver(tag: str):
    m = SEMVER_RE.match(tag)
    return tuple(int(x or 0) for x in m.groups()) if m else None


@lru_cache(maxsize=None)
def tags(repo: str) -> dict[str, str]:
    out = subprocess.run(["git", "ls-remote", "--tags", f"https://github.com/{repo}"],
                         capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(f"git ls-remote failed for {repo}: {out.stderr.strip()}")
    result: dict[str, str] = {}
    for line in out.stdout.splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/") if hasattr(ref, "removeprefix") else ref[len("refs/tags/"):]
        if name.endswith("^{}"):
            result[name[:-3]] = sha          # dereferenced annotated tag wins
        else:
            result.setdefault(name, sha)
    return result


def resolve(repo: str, ref: str, upgrade: bool) -> tuple[str, str]:
    all_tags = tags(repo)
    full = {t: semver(t) for t in all_tags if semver(t) and t.count(".") == 2}
    want = semver(ref)
    if want is None and ref not in all_tags:   # branch ref such as @stable / @main
        out = subprocess.run(["git", "ls-remote", f"https://github.com/{repo}", f"refs/heads/{ref}"],
                             capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.split("\t")[0], ref
        raise RuntimeError(f"{repo}@{ref}: not a tag or branch")
    if upgrade or want is None:
        candidates = full
    elif ref.count(".") == 2:
        if ref not in all_tags:
            raise RuntimeError(f"{repo}@{ref}: tag not found")
        return all_tags[ref], ref
    else:
        major = want[0]
        minor = want[1] if ref.count(".") == 1 else None
        candidates = {t: v for t, v in full.items()
                      if v[0] == major and (minor is None or v[1] == minor)}
    if not candidates:
        if ref in all_tags:
            return all_tags[ref], ref
        raise RuntimeError(f"{repo}@{ref}: no matching release tag")
    best = max(candidates, key=lambda t: candidates[t])
    return all_tags[best], best


def process(path: Path, check: bool, upgrade: bool) -> tuple[int, list[str]]:
    """Returns (references needing a pin, errors). Lines that resolve are rewritten even if others fail."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    unpinned = 0
    changed = False
    errors: list[str] = []
    for i, line in enumerate(lines):
        m = USES_RE.match(line.rstrip("\n"))
        if not m or m["action"].startswith(("./", "docker:")):
            continue
        ref = m["ref"]
        repo = "/".join(m["action"].split("/")[:2])
        if SHA_RE.match(ref) and not upgrade:
            continue
        unpinned += 1
        if check:
            print(f"{path}:{i + 1}: unpinned {m['action']}@{ref}")
            continue
        if SHA_RE.match(ref):  # --upgrade on a pinned line: use the comment (a version, or a branch like stable)
            cm = re.search(r"#\s*([\w][\w./-]*)", m["post"])
            if not cm:
                errors.append(f"{m['action']}@{ref[:12]}: pinned without a '# <version|branch>' comment")
                continue
            ref = cm.group(1)
        try:
            sha, tag = resolve(repo, ref, upgrade)
        except RuntimeError as e:
            errors.append(str(e))
            continue
        new = f"{m['pre']}{m['action']}@{sha} # {tag}\n"
        if new != line:
            lines[i] = new
            changed = True
            print(f"{path}:{i + 1}: {m['action']}@{m['ref']} -> {tag} ({sha[:12]})")
    if changed:
        path.write_text("".join(lines), encoding="utf-8")
    return unpinned, errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--check", action="store_true", help="report unpinned refs, change nothing")
    ap.add_argument("--upgrade", action="store_true", help="move to the latest release (crosses majors)")
    args = ap.parse_args()
    files: list[Path] = []
    for p in map(Path, args.paths):
        files += sorted(p.rglob("*.y*ml")) if p.is_dir() else [p]
    total = 0
    failed = False
    for f in files:
        try:
            count, errors = process(f, args.check, args.upgrade)
        except RuntimeError as e:          # e.g. git ls-remote unreachable
            count, errors = 0, [str(e)]
        total += count
        for e in errors:
            print(f"error: {f}: {e}", file=sys.stderr)
            failed = True
    if failed:
        return 2
    if args.check and total:
        print(f"{total} unpinned action reference(s)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
