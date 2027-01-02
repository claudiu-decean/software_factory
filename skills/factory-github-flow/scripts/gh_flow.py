#!/usr/bin/env python3
"""GitHub glue for the software factory feature flow (stdlib only, Python 3.9+).

  gh_flow.py issue  <spec-dir> [--mode auto|checklist|sub] [--label enhancement] [--type feat|fix]
  gh_flow.py branch <spec-dir|issue-number> [--type feat|fix] [--base main]
  gh_flow.py pr     <spec-dir> [--draft] [--scope X] [--base main]
  gh_flow.py branch <spec-dir|issue> --worktree [--path DIR]   # parallel work, main checkout untouched
  gh_flow.py cleanup <pr|spec-dir> [--force]                   # after merge
  gh_flow.py review <pr> --file review.md --event comment|request-changes --commit SHA
  gh_flow.py automerge <pr>                                    # refuses without an agent review
  gh_flow.py status <pr>
  gh_flow.py doctor [--base main]                              # audit repo flow enforcement

Every command accepts --dry-run (print the gh commands and bodies, call nothing).
State is kept in <spec-dir>/.github-flow.json (issue, sub-issues, branch, pr).
Requires the GitHub CLI (`gh`), authenticated, run from inside the repository.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
STATE_FILE = ".github-flow.json"
SUB_ISSUE_TASK_THRESHOLD = 5
# Marks a review posted by `review`, so `automerge` can tell it from an ordinary comment.
REVIEW_MARK = "<!-- factory-agent-review verdict={} -->"
REVIEW_MARK_RE = re.compile(r"<!-- factory-agent-review verdict=(comment|request-changes) -->\s*\Z")   # not a quoted mark
# On a public repo anyone can post the mark. These are people the owner let in, not proof of write access.
TRUSTED = ("OWNER", "MEMBER", "COLLABORATOR")


class FlowError(RuntimeError):
    pass


# ---------------------------------------------------------------- gh runner
class GH:
    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run

    def __call__(self, *args: str, body: str | None = None, check: bool = True,
                 fake: str = "", body_args: tuple = ("--body-file", "")) -> str:
        argv = ["gh", *args]
        tmp = None
        if body is not None:
            tmp = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
            tmp.write(body)
            tmp.close()
            argv += [body_args[0], body_args[1] + tmp.name]
        try:
            if self.dry_run:
                shown = [a.replace(tmp.name, "<body>") if tmp else a for a in argv]
                print("+ " + " ".join(_quote(a) for a in shown))
                if body is not None:
                    print("  --- body ---\n" + "\n".join("  " + line for line in body.splitlines())
                          + "\n  ------------")
                return fake
            if not shutil.which("gh"):
                raise FlowError("gh CLI not found: install it (brew install gh) and run gh auth login")
            res = subprocess.run(argv, capture_output=True, text=True)
            if check and res.returncode != 0:
                # `gh api` prints only the status on stderr; GitHub's reason is on stdout.
                detail = " ".join(s for s in (res.stderr.strip(), res.stdout.strip()) if s)
                raise FlowError(f"{' '.join(argv[:3])} failed: {detail}")
            return res.stdout.strip() if res.returncode == 0 else ""
        finally:
            if tmp:
                os.unlink(tmp.name)

    def ok(self, *args: str) -> bool:
        """Run and report success instead of raising."""
        if self.dry_run:
            self(*args)
            return True
        res = subprocess.run(["gh", *args], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"warning: gh {' '.join(args[:2])}: {res.stderr.strip()}", file=sys.stderr)
        return res.returncode == 0


def _quote(a: str) -> str:
    return a if re.match(r"^[\w@%+=:,./#-]+$", a) else "'" + a.replace("'", "'\\''") + "'"


# ---------------------------------------------------------------- parsing
def sections(text: str, level: int = 2) -> dict[str, str]:
    """Map heading text -> body for headings of exactly `level` hashes."""
    out: dict[str, str] = {}
    current = None
    buf: list[str] = []
    prefix = "#" * level + " "
    for line in text.splitlines():
        if line.startswith(prefix) and not line.startswith(prefix + "#"):
            if current is not None:
                out[current] = "\n".join(buf).strip()
            current, buf = line[len(prefix):].strip(), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        out[current] = "\n".join(buf).strip()
    return out


def parse_spec(spec_dir: Path) -> dict:
    spec_md = spec_dir / "spec.md"
    if not spec_md.exists():
        raise FlowError(f"{spec_md} not found (write it with define-requirements-spec)")
    text = spec_md.read_text(encoding="utf-8")
    m = re.search(r"^# (?:Spec\s+[^:]*:\s*)?(.+)$", text, flags=re.M)
    title = m.group(1).strip() if m else spec_dir.name
    secs = sections(text)
    problem = secs.get("Problem", "").strip()
    stories = []
    for sm in re.finditer(r"^### (S\d+):\s*(.+?)\n(.*?)(?=^### |^## |\Z)", text, flags=re.M | re.S):
        body = sm.group(3)
        story_line = next((l.strip() for l in body.splitlines() if l.strip().lower().startswith("as a")), "")
        acs = re.findall(r"^\s*-\s*(AC[\d.]+):\s*(.+)$", body, flags=re.M)
        stories.append({"id": sm.group(1), "name": sm.group(2).strip(), "story": story_line, "acs": acs})
    if not any(s["acs"] for s in stories):
        acs = re.findall(r"^\s*-\s*(AC[\d.]+):\s*(.+)$", text, flags=re.M)
        if acs:
            stories.append({"id": "S1", "name": title, "story": "", "acs": acs})
    if not any(s["acs"] for s in stories):
        raise FlowError(f"{spec_md}: no acceptance criteria found ('- AC1.1: Given ...')")
    return {"title": title, "problem": problem, "stories": stories}


TASK_RE = re.compile(r"^## (T\d+)(\s*\[P\])?:\s*(.+?)\s*(?:\(covers ([^)]*)\))?\s*$", re.M)


def parse_tasks(spec_dir: Path) -> list[dict]:
    path = spec_dir / "tasks.md"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    matches = list(TASK_RE.finditer(text))
    tasks = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        tasks.append({
            "id": m.group(1),
            "parallel": bool(m.group(2)),
            "goal": m.group(3).strip(),
            "covers": [c.strip() for c in (m.group(4) or "").split(",") if c.strip()],
            "body": text[m.end():end].strip(),
        })
    return tasks


def test_plan_table(spec_dir: Path) -> str:
    path = spec_dir / "test-plan.md"
    if not path.exists():
        return "_No test-plan.md found._"
    rows = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip().startswith("|")]
    return "\n".join(rows) if rows else "_test-plan.md has no table._"


def slug_of(spec_dir: Path) -> str:
    return re.sub(r"^\d+-", "", spec_dir.name)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40].strip("-") or "change"


def load_state(spec_dir: Path) -> dict:
    p = spec_dir / STATE_FILE
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(spec_dir: Path, state: dict) -> None:
    (spec_dir / STATE_FILE).write_text(json.dumps(state, indent=2) + "\n")


def render(template: str, **values: str) -> str:
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def number_from_url(url: str) -> int:
    m = re.search(r"/(?:issues|pull)/(\d+)\s*$", url.strip())
    if not m:
        raise FlowError(f"could not parse a number from gh output: {url!r}")
    return int(m.group(1))


def set_field(md_path: Path, field: str, value: str) -> None:
    """Set a '- **Field:** value' line; insert it after the title if missing."""
    line = f"- **{field}:** {value}"
    if not md_path.exists():
        md_path.write_text(f"# Status\n\n{line}\n", encoding="utf-8")
        return
    text = md_path.read_text(encoding="utf-8")
    pattern = re.compile(rf"^- \*\*{re.escape(field)}:\*\*.*$", re.M)
    if pattern.search(text):
        text = pattern.sub(line, text, count=1)
    else:
        lines = text.splitlines()
        idx = next((i for i, l in enumerate(lines) if l.startswith("# ")), -1)
        lines.insert(idx + 1, "\n" + line if idx >= 0 else line)
        text = "\n".join(lines) + "\n"
    md_path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- commands
def cmd_issue(args, gh: GH) -> dict:
    """Create the issue (and sub-issues). State is saved after every GitHub write, so a
    failed run can simply be re-run: it resumes instead of creating duplicates."""
    spec_dir = Path(args.spec_dir).resolve()
    state = load_state(spec_dir)
    if state.get("complete") or (state.get("issue") and state.get("mode") != "sub"):
        raise FlowError(f"issue #{state['issue']} already exists for this spec ({state.get('issue_url')})")
    resuming = bool(state.get("issue"))
    spec = parse_spec(spec_dir)
    tasks = parse_tasks(spec_dir)
    mode = state.get("mode") or args.mode
    if mode == "auto":
        mode = "sub" if (len(tasks) > SUB_ISSUE_TASK_THRESHOLD or any(t["parallel"] for t in tasks)) else "checklist"
    repo = state.get("repo") or gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner",
                                   fake="OWNER/REPO")
    label = ["--label", args.label] if args.label else []

    def persist() -> None:
        if not args.dry_run:
            save_state(spec_dir, state)

    if resuming:
        number, url = int(state["issue"]), state["issue_url"]
        print(f"resuming: issue #{number} exists; completing sub-issues", file=sys.stderr)
    else:
        stories_md = "\n".join(
            f"- **{s['id']} {s['name']}**" + (f": {s['story']}" if s["story"] else "") for s in spec["stories"])
        acs_md = "\n".join(f"- [ ] **{ac}**: {text}" for s in spec["stories"] for ac, text in s["acs"])
        if mode == "checklist":
            tasks_md = "\n".join(
                f"- [ ] {t['id']}: {t['goal']}" + (f" (covers {', '.join(t['covers'])})" if t["covers"] else "")
                for t in tasks) or "_Tasks will be added by define-task-breakdown._"
        else:
            tasks_md = "_Tracked as sub-issues (see below)._"
        rel_spec = os.path.relpath(spec_dir / "spec.md")
        body = render("issue-body.md", problem=spec["problem"] or "_See spec._", stories=stories_md,
                      acceptance_criteria=acs_md, tasks=tasks_md, spec_path=rel_spec)
        prefix = "fix: " if args.type == "fix" else ""
        url = gh("issue", "create", "--title", prefix + spec["title"], *label, body=body,
                 fake="https://github.com/OWNER/REPO/issues/0")
        number = number_from_url(url)
        state = {"issue": number, "issue_url": url, "mode": mode, "sub_issues": [], "repo": repo,
                 "type": args.type, "complete": False}
        persist()

    if mode == "sub":
        done = {s["task"]: s for s in state.get("sub_issues", [])}
        for t in tasks:
            entry = done.get(t["id"])
            if entry and entry.get("linked"):
                continue
            if not entry:
                sub_body = render("sub-issue-body.md", parent=f"#{number}", goal=t["goal"],
                                  covers=", ".join(t["covers"]) or "n/a", details=t["body"] or "_See tasks.md._")
                sub_url = gh("issue", "create", "--title", f"{spec['title']}: {t['id']} {t['goal']}", *label,
                             body=sub_body, fake=f"https://github.com/OWNER/REPO/issues/0{t['id'][1:]}")
                entry = {"task": t["id"], "number": number_from_url(sub_url), "url": sub_url, "linked": False}
                state["sub_issues"].append(entry)
                persist()
            sub_id = gh("api", f"repos/{repo}/issues/{entry['number']}", "--jq", ".id", fake="0")
            gh("api", "-X", "POST", f"repos/{repo}/issues/{number}/sub_issues", "-F", f"sub_issue_id={sub_id}",
               fake="{}")
            entry["linked"] = True
            persist()

    new_dir = spec_dir.parent / f"{number}-{slug_of(spec_dir)}"
    result = {"issue": number, "issue_url": url, "mode": mode,
              "sub_issues": [{k: v for k, v in s.items() if k != "linked"} for s in state.get("sub_issues", [])],
              "spec_dir": os.path.relpath(new_dir), "repo": repo}
    if args.dry_run:
        result["spec_dir"] = os.path.relpath(spec_dir.parent / f"<issue>-{slug_of(spec_dir)}")
        return result
    if new_dir != spec_dir:
        if new_dir.exists():
            raise FlowError(f"cannot rename spec dir: {new_dir} exists (state kept in {spec_dir})")
        spec_dir.rename(new_dir)
    set_field(new_dir / "spec.md", "Issue", url)
    set_field(new_dir / "status.md", "Issue", url)
    state["complete"] = True
    save_state(new_dir, state)
    return result


def resolve_issue(target: str, gh: GH) -> tuple[int, str, Path | None]:
    if target.isdigit():
        title = gh("issue", "view", target, "--json", "title", "-q", ".title", fake="change")
        return int(target), slugify(title), None
    spec_dir = Path(target).resolve()
    state = load_state(spec_dir)
    if not state.get("issue"):
        raise FlowError(f"{spec_dir}: no issue recorded; run `gh_flow.py issue {target}` first")
    return int(state["issue"]), slug_of(spec_dir), spec_dir


def git(*args: str, dry_run: bool = False, cwd: Path | None = None, check: bool = True) -> str:
    if dry_run:
        print("+ git " + " ".join(_quote(a) for a in args) + (f"   (in {cwd})" if cwd else ""))
        return ""
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise FlowError(f"git {' '.join(args[:2])} failed: {res.stderr.strip() or res.stdout.strip()}")
    return res.stdout.strip()


def repo_root() -> Path:
    """Top level of the checkout we are in (a linked worktree returns itself)."""
    return Path(git("rev-parse", "--show-toplevel"))


def main_worktree() -> Path:
    """The primary checkout, even when called from inside a linked worktree."""
    first = git("worktree", "list", "--porcelain").splitlines()[0]
    return Path(first[len("worktree "):])


def cmd_branch(args, gh: GH) -> dict:
    number, slug, spec_dir = resolve_issue(args.target, gh)
    kind = args.type or (load_state(spec_dir).get("type") if spec_dir else None) or "feat"
    name = f"{kind}/{number}-{slug}"
    if not args.worktree:
        gh("issue", "develop", str(number), "--name", name, "--base", args.base, "--checkout")
        if spec_dir and not args.dry_run:
            state = load_state(spec_dir)
            state.update({"branch": name, "type": kind})      # pr uses the same type for its title
            save_state(spec_dir, state)
            set_field(spec_dir / "status.md", "Branch", f"`{name}`")
        return {"issue": number, "branch": name}

    # --worktree: link the branch on GitHub, but check it out in a separate folder
    root = repo_root()
    main = main_worktree()
    path = Path(args.path).resolve() if args.path else main.parent / f"{main.name}.worktrees" / f"{number}-{slug}"
    if path.exists():
        raise FlowError(f"worktree path {path} already exists; pass --path or run cleanup first")
    gh("issue", "develop", str(number), "--name", name, "--base", args.base)
    git("fetch", "-q", "origin", name, dry_run=args.dry_run)
    if not args.dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
    if not args.dry_run and git("branch", "--list", name):      # reuse an existing local branch
        git("worktree", "add", "-q", str(path), name)
        git("branch", "-q", f"--set-upstream-to=origin/{name}", name)
    else:
        git("worktree", "add", "-q", "--track", "-b", name, str(path), f"origin/{name}", dry_run=args.dry_run)
    result = {"issue": number, "branch": name, "worktree": str(path)}
    if spec_dir and not args.dry_run:
        rel = spec_dir.relative_to(root)
        tracked = git("ls-files", "--", str(rel), cwd=root)
        target_dir = spec_dir
        if not tracked:                       # untracked spec belongs with the work: move it
            target_dir = path / rel
            target_dir.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(spec_dir), str(target_dir))
            result["spec_dir"] = str(target_dir)
        state = load_state(target_dir)
        state.update({"branch": name, "type": kind, "worktree": str(path)})
        save_state(target_dir, state)
        set_field(target_dir / "status.md", "Branch", f"`{name}`")
        set_field(target_dir / "status.md", "Worktree", f"`{path}`")
    return result


def worktree_for(branch: str) -> Path | None:
    current = None
    for line in git("worktree", "list", "--porcelain", cwd=main_worktree()).splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree "):])
        elif line == f"branch refs/heads/{branch}":
            return current
    return None


def cmd_cleanup(args, gh: GH) -> dict:
    target = args.target
    if not target.isdigit():               # spec dir: find the PR from state, else from the branch
        state = load_state(Path(target).resolve())
        if state.get("pr"):
            target = str(state["pr"])
        elif state.get("branch"):
            target = gh("pr", "list", "--head", state["branch"], "--state", "all", "--json", "number",
                        "-q", ".[0].number", fake="0")
        if not target or not target.isdigit():
            raise FlowError("no PR found for this spec; pass the PR number")
    info = json.loads(gh("pr", "view", target, "--json", "state,headRefName",
                         fake='{"state": "MERGED", "headRefName": "BRANCH"}') or "{}")
    if info.get("state") != "MERGED":
        raise FlowError(f"PR #{target} is {info.get('state', 'unknown')}, not merged; nothing removed")
    branch = info["headRefName"]
    result = {"pr": int(target), "branch": branch, "worktree_removed": False, "branch_deleted": False}
    root = main_worktree()                 # run from the primary checkout, even if called inside the worktree
    here = Path.cwd().resolve()
    wt = None if args.dry_run else worktree_for(branch)
    if wt and wt.resolve() != root.resolve():
        dirty = git("status", "--porcelain", cwd=wt)
        if dirty and not args.force:
            raise FlowError(f"worktree {wt} has uncommitted changes:\n{dirty}\nCommit or discard them, "
                            "or re-run with --force")
        git("worktree", "remove", *(["--force"] if args.force else []), str(wt), cwd=root, dry_run=args.dry_run)
        result["worktree_removed"] = True
        result["worktree"] = str(wt)
        if here == wt.resolve() or wt.resolve() in here.parents:
            print(f"note: your current directory was inside the removed worktree; cd {root}", file=sys.stderr)
    elif not args.dry_run and not wt:
        # Branch still here but no worktree: a plain checkout. Both gone: gh removed them on an instant merge.
        result["worktree"] = "none" if git("branch", "--list", branch, cwd=root) else "already removed"
    current = git("branch", "--show-current", cwd=root) if not args.dry_run else ""
    if current == branch:
        git("switch", "-q", "main", cwd=root, dry_run=args.dry_run)
        current = "main"
    if args.dry_run or git("branch", "--list", branch, cwd=root):
        git("branch", "-D", branch, cwd=root, dry_run=args.dry_run)   # squash merges need -D
        result["branch_deleted"] = True
    git("fetch", "-q", "--prune", "origin", cwd=root, dry_run=args.dry_run)
    if current == "main":
        git("merge", "-q", "--ff-only", "origin/main", cwd=root, dry_run=args.dry_run)
        result["main_updated"] = True
    git("worktree", "prune", cwd=root, dry_run=args.dry_run)
    parent = root.parent / f"{root.name}.worktrees"   # default home of --worktree checkouts
    if not args.dry_run and parent.is_dir() and not any(parent.iterdir()):
        parent.rmdir()
        result["removed_empty_dir"] = str(parent)
    return result


def pr_body(spec_dir: Path, state: dict, spec: dict) -> str:
    closes = [f"Closes #{state['issue']}"] + [f"Closes #{s['number']}" for s in state.get("sub_issues", [])]
    summary = (spec["problem"].split("\n\n")[0] if spec["problem"] else spec["title"]).strip()
    rel = os.path.relpath(spec_dir / "spec.md")
    head = [
        "## Summary", summary, "", " · ".join(closes) + f" · Spec: `{rel}`", "",
        "## Test plan", test_plan_table(spec_dir), "",
    ]
    tmpl_path = Path(".github/pull_request_template.md")
    tmpl = tmpl_path.read_text(encoding="utf-8") if tmpl_path.exists() else \
        (TEMPLATES / "pr-tail.md").read_text(encoding="utf-8")
    kept = [f"## {name}\n{body}" for name, body in sections(tmpl).items()
            if name.lower() not in ("summary", "test plan")]
    return "\n".join(head) + "\n" + "\n\n".join(kept).strip() + "\n"


def approval_warning(required: bool | None, auto: bool) -> str | None:
    if required:
        return None
    if required is None:
        return "could not confirm that the base branch requires an approval: check before relying on it"
    return "base branch requires 0 approvals: " + (
        "auto-merge will merge without human approval" if auto
        else "nothing on GitHub stops a merge without human approval")


def approval_required(gh: GH, data: dict | None, base: str) -> bool | None:
    """Whether merging into `base` waits for a review; None when that cannot be told (or a dry run).

    `data` is None when the PR could not be read.

    reviewDecision is empty when GitHub requires none, and also reflects classic branch protection
    and code owners; the rules endpoint gives the ruleset's approval count.
    """
    raw = gh("api", f"repos/{{owner}}/{{repo}}/rules/branches/{base}", check=False)
    if gh.dry_run:
        return None
    if not raw:
        print(f"note: could not read the branch rules for {base}; relying on reviewDecision", file=sys.stderr)
    count = max((r.get("parameters", {}).get("required_approving_review_count", 0)
                 for r in json.loads(raw or "[]") if r.get("type") == "pull_request"), default=0)
    if count > 0 or (data or {}).get("reviewDecision"):
        return True
    return None if not raw or data is None else False


def cmd_pr(args, gh: GH) -> dict:
    spec_dir = Path(args.spec_dir).resolve()
    state = load_state(spec_dir)
    if not state.get("issue"):
        raise FlowError(f"{spec_dir}: no issue recorded; run `gh_flow.py issue` first")
    if state.get("pr"):
        raise FlowError(f"PR #{state['pr']} already exists for this spec")
    spec = parse_spec(spec_dir)
    kind = state.get("type", "feat")
    scope = f"({args.scope})" if args.scope else ""
    title_text = spec["title"]
    first_word = re.split(r"[\s-]", title_text, maxsplit=1)[0]
    if first_word[1:] == first_word[1:].lower():   # "Export" -> "export"; keep "GitHub", "CSV", "API"
        title_text = title_text[:1].lower() + title_text[1:]
    title = f"{kind}{scope}: {title_text}"
    extra = ["--draft"] if args.draft else []
    url = gh("pr", "create", "--title", title, "--base", args.base, *extra,
             body=pr_body(spec_dir, state, spec), fake="https://github.com/OWNER/REPO/pull/0")
    number = number_from_url(url)
    # The PR exists now, so a failed read must not stop us from recording it.
    view = gh("pr", "view", str(number), "--json", "reviewDecision", check=False, fake="{}")
    required = approval_required(gh, json.loads(view) if view else None, args.base)
    if not args.dry_run:
        state.update({"pr": number, "pr_url": url, "auto_merge": False})
        save_state(spec_dir, state)
        set_field(spec_dir / "status.md", "PR", url)
    result = {"pr": number, "url": url, "title": title, "auto_merge": False, "approval_required": required,
              "next": "agent review: have a separate reviewer agent review the PR and post it with "
                      f"`{review_command(number)}`, then run `gh_flow.py automerge {number}`"}
    warning = None if args.dry_run else approval_warning(required, False)
    if warning:
        result["warning"] = warning
    return result


def agent_review(data: dict) -> str:
    """State of the agent review: missing | untrusted | outdated | changes_requested | done.

    Requested changes stand until there is a new commit: a second review of the same commit cannot lift them.
    """
    marked = [(r, m.group(1)) for r in data.get("reviews") or [] if r.get("state") != "PENDING"
              for m in [REVIEW_MARK_RE.search(r.get("body") or "")] if m]
    trusted = [(r, verdict) for r, verdict in marked if r.get("authorAssociation") in TRUSTED]
    if not trusted:
        return "untrusted" if marked else "missing"
    head = data.get("headRefOid")
    verdicts = [verdict for r, verdict in trusted if head and (r.get("commit") or {}).get("oid") == head]
    if not verdicts:
        return "outdated"
    return "changes_requested" if "request-changes" in verdicts else "done"


def person_requests_changes(data: dict) -> str | None:
    """Where people's open change requests are: "head" (the current commit), "older" or None.

    GitHub does not enforce them when 0 approvals are required, so `automerge` does.
    """
    latest = {}
    for r in data.get("reviews") or []:   # oldest first
        if (r.get("authorAssociation") in TRUSTED and r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED")
                and not REVIEW_MARK_RE.search(r.get("body") or "")):
            latest[(r.get("author") or {}).get("login")] = r
    commits = [(r.get("commit") or {}).get("oid") for r in latest.values() if r["state"] == "CHANGES_REQUESTED"]
    if not commits:
        return None
    return "head" if data.get("headRefOid") in commits else "older"


def enable_auto_merge(gh: GH, pr: str, head: str) -> bool:
    ok = gh.ok("pr", "merge", pr, "--auto", "--squash", "--delete-branch", "--match-head-commit", head)
    if not ok:
        print("warning: could not enable auto-merge. Enable 'Allow auto-merge' in the repo settings "
              "(factory-new-project/scripts/github_setup.sh does this) and ensure main has a ruleset "
              f"with required checks, then run: gh_flow.py automerge {pr}", file=sys.stderr)
    return ok


REVIEW_PROBLEMS = {
    "missing": "no agent review is posted",
    "untrusted": "an agent review is posted, but its author is not trusted (not an owner, member or collaborator)",
    "outdated": "the agent review is for an older commit",
    "changes_requested": "the agent review requests changes",
}


def cmd_automerge(args, gh: GH) -> dict:
    data = json.loads(gh("pr", "view", args.pr, "--json", "headRefOid,reviews,state",
                         fake='{"headRefOid":"HEAD"}'))
    if not args.dry_run:
        if data.get("state") != "OPEN":
            raise FlowError(f"PR #{args.pr} is {str(data.get('state')).lower()}, not open")
        problem = REVIEW_PROBLEMS.get(agent_review(data))
        if problem:
            raise FlowError(f"PR #{args.pr}: {problem}. A separate reviewer agent must review the current commit "
                            f"and post it with `{review_command(args.pr)}` before auto-merge can be enabled")
        if person_requests_changes(data):
            raise FlowError(f"PR #{args.pr}: a person requested changes. Address them and ask for a new review first")
    return {"pr": int(args.pr), "auto_merge": enable_auto_merge(gh, args.pr, data["headRefOid"])}


def review_command(pr) -> str:
    return f"gh_flow.py review {pr} --file <report> --event comment|request-changes --commit <reviewed SHA>"


def cmd_review(args, gh: GH) -> dict:
    if args.event == "approve":
        raise FlowError("agents never approve PRs: approval is the human gate "
                        "(and GitHub blocks approving your own PR). Use comment or request-changes.")
    head = gh("pr", "view", args.pr, "--json", "headRefOid", "--jq", ".headRefOid", fake=args.commit).strip()
    if head != args.commit:
        if head.startswith(args.commit):
            raise FlowError(f"--commit needs the full SHA: {head}")
        raise FlowError(f"PR #{args.pr} is now at {head}, not at the reviewed {args.commit}: review the new commits")
    body = Path(args.file).read_text(encoding="utf-8").rstrip() + "\n\n" + REVIEW_MARK.format(args.event) + "\n"
    if args.event == "request-changes":
        body = "> **Verdict: request changes.** Treat the findings below as blocking.\n\n" + body
    # Always a comment: `automerge` reads the verdict from the mark. A formal request for changes is refused on
    # your own PR, and elsewhere only an approval could lift it, which agents never give. `gh pr review` would
    # post on whatever the head is by then; the API pins the reviewed commit.
    gh("api", f"repos/{{owner}}/{{repo}}/pulls/{args.pr}/reviews", "-f", f"commit_id={head}",
       "-f", "event=COMMENT", body=body, body_args=("-F", "body=@"))
    return {"pr": int(args.pr), "event": args.event}


def cmd_status(args, gh: GH) -> dict:
    fields = "number,url,state,isDraft,reviewDecision,baseRefName,mergeStateStatus,autoMergeRequest,statusCheckRollup,headRefOid,reviews"
    raw = gh("pr", "view", args.pr, "--json", fields, fake="{}")
    data = json.loads(raw or "{}")
    counts: dict[str, int] = {}
    failing = []
    for c in data.get("statusCheckRollup") or []:
        result = (c.get("conclusion") or c.get("state") or c.get("status") or "PENDING").upper()
        counts[result] = counts.get(result, 0) + 1
        if result in ("FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED"):
            failing.append(c.get("name") or c.get("context"))
    required = approval_required(gh, data, data.get("baseRefName") or "main")
    unknown = required is None and not args.dry_run
    review = data.get("reviewDecision") or (
        "NOT_REQUIRED" if required is False else "UNKNOWN" if unknown else "REVIEW_REQUIRED")
    agent, auto = agent_review(data), bool(data.get("autoMergeRequest"))
    person, merge_state = person_requests_changes(data), data.get("mergeStateStatus")
    ask = {True: "", False: "ask the owner, then "}.get(required, "check the approval rules, then ")
    off = f"turn auto-merge off (`gh pr merge {args.pr} --disable-auto`), then " if auto else ""
    again = "push, and have the reviewer agent review the new commits"
    update = (f"run `gh pr update-branch {args.pr} --rebase`. If the PR touches .github/workflows/, gh needs the "
              "workflow scope: `gh auth refresh -h github.com -s workflow`")
    if data.get("state") == "MERGED":
        nxt = "merged: issue closes automatically; run ops/observability follow-ups if any"
    elif data.get("state") == "CLOSED":
        nxt = "closed without merging: nothing to do"
    elif failing:
        nxt = f"{off}fix failing checks: {', '.join(failing)}, {again}"
        if agent == "done":   # otherwise the re-run could merge unreviewed commits
            nxt += ". If a check is only flaky, a re-run is enough: `gh run rerun <run id> --failed`"
    elif agent == "changes_requested":
        nxt = f"{off}fix the agent review's findings, {again}. If you dispute a finding, ask the user"
    elif person == "head" or ((person or review == "CHANGES_REQUESTED") and agent != "done"):
        nxt = f"{off}address the requested changes, {again}; then ask whoever requested them to review again"
    elif person or review == "CHANGES_REQUESTED":
        nxt = (f"{off}ask whoever requested changes to review the current commit, or to dismiss their review: "
               "it has no open agent findings, so there is nothing to push")
    elif merge_state == "DIRTY":
        nxt = f"{off}merge main into the branch and resolve the conflicts, {again}"
    elif data.get("isDraft") and agent == "done":
        nxt = f"draft: run `gh pr ready {args.pr}` when it is finished, then check the status again"
    elif merge_state == "BEHIND" and agent == "done" and auto:
        nxt = f"branch is behind main (auto-merge waits): {update}"
    elif merge_state == "BEHIND" and agent == "done":
        nxt = (f"branch is behind main: {ask}run `gh_flow.py automerge {args.pr}` first, because a rebase "
               f"outdates the review; then {update}")
    elif merge_state == "BEHIND" and agent == "outdated" and auto:
        nxt = (f"if anything but `gh pr update-branch` changed since the agent review, {off}have the reviewer agent "
               f"review it. Otherwise {update}")
    elif merge_state == "BEHIND":
        nxt = f"branch is behind main: {off}{update}. Then have the reviewer agent review the PR"
    elif agent in ("missing", "untrusted"):
        nxt = (f"{REVIEW_PROBLEMS[agent]}: {off}have a separate reviewer agent review the PR and post it "
               f"with `{review_command(args.pr)}`")
    elif agent == "outdated":
        nxt = f"commits were added after the agent review: {off}have the reviewer agent review them"
        if auto:
            nxt += ". Nothing to do if the only change since was `gh pr update-branch`"
    elif required is False and data.get("autoMergeRequest"):
        nxt = "no approval required: auto-merge will merge without human approval once checks pass"
    elif required is False and review != "APPROVED":
        nxt = f"no approval required: ask the owner before running `gh_flow.py automerge {args.pr}`"
    elif unknown and review == "UNKNOWN":
        nxt = "could not read the approval rules: check them before assuming this waits for a review"
    elif review != "APPROVED":
        nxt = "waiting for human approval"
    elif not data.get("autoMergeRequest"):
        nxt = f"approved: enable auto-merge with `gh_flow.py automerge {args.pr}`"
    else:
        nxt = "approved; auto-merge will merge when checks finish"
    result = {"pr": data.get("number"), "url": data.get("url"), "state": data.get("state"),
            "draft": data.get("isDraft"), "review": review, "agent_review": agent, "merge_state": data.get("mergeStateStatus"),
            "auto_merge": bool(data.get("autoMergeRequest")), "checks": counts, "failing": failing,
            "next": nxt, "approval_required": required}
    warning = None if args.dry_run else approval_warning(required, bool(data.get("autoMergeRequest")))
    if auto and agent != "done" and data.get("state") == "OPEN":
        risk = (f"auto-merge is on but {REVIEW_PROBLEMS[agent]}: turn it off with "
                f"`gh pr merge {args.pr} --disable-auto`")
        if agent == "outdated":
            risk += ", unless the only change since the review was `gh pr update-branch`"
        warning = f"{risk}. {warning}" if warning else risk
    if warning:
        result["warning"] = warning
    return result


def _has_factory_flow_context(checks_obj: object) -> bool:
    """True when a classic required_status_checks object lists 'factory-flow'."""
    if not isinstance(checks_obj, dict):
        return False
    contexts = checks_obj.get("contexts")
    if isinstance(contexts, list) and "factory-flow" in contexts:
        return True
    items = checks_obj.get("checks")
    if isinstance(items, list):
        return any(
            isinstance(c, dict) and c.get("context") == "factory-flow" for c in items
        )
    return False


def _rules_require_pr_and_check(rules: object) -> bool:
    if not isinstance(rules, list):
        return False
    has_pr = False
    has_check = False
    for r in rules:
        if not isinstance(r, dict):
            continue
        rtype = r.get("type")
        if rtype == "pull_request":
            has_pr = True
        elif rtype == "required_status_checks":
            params = r.get("parameters") or {}
            checks = params.get("required_status_checks") if isinstance(params, dict) else []
            if isinstance(checks, list) and any(
                isinstance(c, dict) and c.get("context") == "factory-flow" for c in checks
            ):
                has_check = True
    return has_pr and has_check


def cmd_doctor(args: argparse.Namespace, gh: GH) -> dict:
    """Audit local and GitHub enforcement for the mandatory factory flow.

    Always exits 0 (matching other gh_flow.py commands); inspect JSON 'ok' field.
    """
    root = Path(git("rev-parse", "--show-toplevel"))
    checks: dict[str, bool] = {}
    hints: list[str] = []

    wf = root / ".github/workflows/factory-flow.yml"
    checks["factory_flow_workflow"] = wf.is_file()
    if not checks["factory_flow_workflow"]:
        hints.append("Add .github/workflows/factory-flow.yml from factory-new-project templates.")

    pc = root / ".pre-commit-config.yaml"
    pc_lines = [
        line for line in (pc.read_text(encoding="utf-8").splitlines() if pc.is_file() else [])
        if not line.lstrip().startswith("#")
    ]
    pc_active = "\n".join(pc_lines)
    checks["no_commit_to_branch"] = "no-commit-to-branch" in pc_active
    if not checks["no_commit_to_branch"]:
        hints.append("Add 'no-commit-to-branch' (main, master) to .pre-commit-config.yaml.")
    checks["pre_push_guard"] = "factory-pre-push-guard" in pc_active
    if not checks["pre_push_guard"]:
        hints.append("Add 'factory-pre-push-guard' (stages: [pre-push]) to .pre-commit-config.yaml.")

    agents = root / "AGENTS.md"
    agents_text = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    checks["agents_md_flow"] = (
        "factory-github-flow" in agents_text and "separate agent" in agents_text.lower()
    )
    if not checks["agents_md_flow"]:
        hints.append(
            "Refresh AGENTS.md '## Software factory' section using factory-bootstrap."
        )

    base = args.base
    repo_raw = gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner",
                  check=False, fake="owner/repo")
    prot_ok = False
    if gh.dry_run:
        gh("api", f"repos/{repo_raw}/branches/{base}/protection", check=False)
        gh("api", f"repos/{repo_raw}/rules/branches/{base}", check=False)
        prot_ok = True
    elif repo_raw:
        prot_raw = gh("api", f"repos/{repo_raw}/branches/{base}/protection", check=False)
        rules_raw = gh("api", f"repos/{repo_raw}/rules/branches/{base}", check=False)
        if prot_raw:
            try:
                prot = json.loads(prot_raw)
                prot_ok = (
                    prot.get("required_pull_request_reviews") is not None
                    and _has_factory_flow_context(prot.get("required_status_checks"))
                )
            except ValueError:
                prot_ok = False
        if not prot_ok and rules_raw:
            try:
                prot_ok = _rules_require_pr_and_check(json.loads(rules_raw))
            except ValueError:
                prot_ok = False
    checks["branch_protection"] = prot_ok
    if not prot_ok:
        hints.append(
            f"Protect '{base}' on GitHub: require pull requests and the 'factory-flow' check."
        )

    return {"ok": all(checks.values()), "checks": checks, "hints": hints}


def pr_number(value: str) -> str:
    if not re.fullmatch(r"[0-9]+", value):
        raise argparse.ArgumentTypeError(f"expected a PR number, got {value!r}")
    return value


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="print gh commands, call nothing")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("issue", help="create the GitHub issue (and sub-issues) for a spec")
    p.add_argument("spec_dir")
    p.add_argument("--mode", choices=["auto", "checklist", "sub"], default="auto")
    p.add_argument("--label", default="enhancement")
    p.add_argument("--type", choices=["feat", "fix"], default="feat")
    p.set_defaults(func=cmd_issue)

    p = sub.add_parser("branch", help="create a branch linked to the issue and check it out")
    p.add_argument("target", help="spec dir or issue number")
    p.add_argument("--type", choices=["feat", "fix", "chore", "docs", "refactor"])
    p.add_argument("--base", default="main")
    p.add_argument("--worktree", action="store_true",
                   help="check the branch out in a separate worktree (default ../<repo>.worktrees/<n>-<slug>)")
    p.add_argument("--path", help="worktree location (with --worktree)")
    p.set_defaults(func=cmd_branch)

    p = sub.add_parser("cleanup", help="after merge: remove worktree and branch, prune, fast-forward main")
    p.add_argument("target", help="PR number or spec dir")
    p.add_argument("--force", action="store_true", help="remove the worktree even with uncommitted changes")
    p.set_defaults(func=cmd_cleanup)

    p = sub.add_parser("pr", help="open the PR (Closes #issue, test plan); auto-merge waits for the agent review")
    p.add_argument("spec_dir")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--scope")
    p.add_argument("--base", default="main")
    p.add_argument("--no-auto-merge", action="store_true", help=argparse.SUPPRESS)  # always off; kept for callers
    p.set_defaults(func=cmd_pr)

    p = sub.add_parser("automerge", help="enable auto-merge (squash, delete branch) once the agent review is posted")
    p.add_argument("pr", type=pr_number)
    p.set_defaults(func=cmd_automerge)

    p = sub.add_parser("review", help="post a review report to a PR (never approves)")
    p.add_argument("pr", type=pr_number)
    p.add_argument("--file", required=True)
    p.add_argument("--event", choices=["comment", "request-changes", "approve"], required=True,
                   help="request-changes for Blocker or Major findings")
    p.add_argument("--commit", required=True, help="full SHA that was reviewed; refuses if the PR has moved on")
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("status", help="summarize review, checks and auto-merge state")
    p.add_argument("pr", type=pr_number)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("doctor", help="check repo flow enforcement (exits 0; check JSON 'ok' field)")
    p.add_argument("--base", default="main")
    p.set_defaults(func=cmd_doctor)

    # allow --dry-run after the subcommand too
    raw = list(sys.argv[1:] if argv is None else argv)
    dry = "--dry-run" in raw
    raw = [a for a in raw if a != "--dry-run"]
    args = ap.parse_args(raw)
    args.dry_run = dry
    try:
        result = args.func(args, GH(dry))
    except FlowError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
