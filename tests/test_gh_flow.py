"""Tests for skills/factory-github-flow/scripts/gh_flow.py using a fake gh CLI."""
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/factory-github-flow/scripts/gh_flow.py"
FAKE = Path(__file__).resolve().parent / "fake_gh.py"

SPEC = """# Spec 0001: Export invoices as CSV

- **Status:** Approved
- **Issue:** <link>

## Problem
Accountants re-type invoices into spreadsheets every month.

More context here.

## Users and stories
### S1: Download CSV
As an accountant, I want to download invoices as CSV, so that I can import them.

**Acceptance criteria**
- AC1.1: Given invoices exist, when I click export, then a CSV downloads.
- AC1.2: Given no invoices, when I click export, then I see an empty-state message.

## Non-goals
- PDF export
"""


def agent_review(verdict="comment", commit="abc123", association="OWNER", marker=True, state="COMMENTED",
                 login="bot"):
    """One entry of `gh pr view --json reviews`; the fake PR's head commit is abc123."""
    mark = f"\n\n<!-- factory-agent-review verdict={verdict} -->" if marker else ""
    return {"body": f"Report{mark}", "authorAssociation": association, "commit": {"oid": commit},
            "state": state, "author": {"login": login}}


REVIEWED = {"FAKE_GH_REVIEWS": json.dumps([agent_review()])}


def tasks_md(n, parallel=False):
    out = ["# Tasks 0001: Export invoices as CSV", ""]
    for i in range(1, n + 1):
        p = " [P]" if parallel and i == 2 else ""
        out += [f"## T{i}{p}: Step {i}  (covers AC1.{min(i, 2)})", f"- [ ] Write failing test {i}", ""]
    return "\n".join(out)


TEST_PLAN = """# Test plan 0001

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | unit | test_export_rows | tests/test_export.py | planned |
| TC2 | AC1.1 | integration | test_export_endpoint | tests/integration/test_api.py | planned |
"""


class GhFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.spec = self.repo / "docs/specs/0001-export-csv"
        self.spec.mkdir(parents=True)
        (self.spec / "spec.md").write_text(SPEC)
        (self.spec / "test-plan.md").write_text(TEST_PLAN)
        (self.spec / "status.md").write_text("# Status: 0001\n\n- **Track:** Full\n")
        bindir = Path(self.tmp.name) / "bin"
        bindir.mkdir()
        (bindir / "gh").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n')
        (bindir / "gh").chmod(0o755)
        self.log = Path(self.tmp.name) / "gh.log"
        self.env = dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ['PATH']}", FAKE_GH_LOG=str(self.log))

    def tearDown(self):
        self.tmp.cleanup()

    def run_flow(self, *args, env=None, ok=True):
        res = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.repo, capture_output=True,
                             text=True, env=dict(self.env, **(env or {})))
        if ok:
            self.assertEqual(res.returncode, 0, res.stderr)
        return res

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(l) for l in self.log.read_text().splitlines()]

    # TC18 (#10 AC2.4): output is compact JSON on one line
    def test_output_is_compact_json(self):
        out = self.run_flow("issue", "docs/specs/0001-export-csv").stdout.strip()
        self.assertEqual(out.count("\n"), 0, out)
        self.assertNotIn('": ', out)
        self.assertEqual(json.loads(out)["issue"], 100)

    def test_issue_checklist_mode(self):
        (self.spec / "tasks.md").write_text(tasks_md(3))
        out = json.loads(self.run_flow("issue", "docs/specs/0001-export-csv").stdout)
        self.assertEqual(out["mode"], "checklist")
        self.assertEqual(out["issue"], 100)
        create = [c for c in self.calls() if c["argv"][:2] == ["issue", "create"]]
        self.assertEqual(len(create), 1)
        self.assertIn("Export invoices as CSV", create[0]["argv"])
        self.assertIn("--label", create[0]["argv"])
        body = create[0]["body"]
        self.assertIn("- [ ] **AC1.1**: Given invoices exist", body)
        self.assertIn("- [ ] T3: Step 3 (covers AC1.2)", body)
        new_dir = self.repo / "docs/specs/100-export-csv"
        self.assertTrue(new_dir.is_dir())
        self.assertFalse(self.spec.exists())
        self.assertIn("- **Issue:** https://github.com/acme/demo/issues/100", (new_dir / "spec.md").read_text())
        self.assertIn("issues/100", (new_dir / "status.md").read_text())
        state = json.loads((new_dir / ".github-flow.json").read_text())
        self.assertEqual(state["issue"], 100)

    def test_issue_sub_mode_when_many_tasks(self):
        (self.spec / "tasks.md").write_text(tasks_md(6))
        out = json.loads(self.run_flow("issue", "docs/specs/0001-export-csv").stdout)
        self.assertEqual(out["mode"], "sub")
        self.assertEqual(len(out["sub_issues"]), 6)
        links = [c["argv"] for c in self.calls() if "sub_issues" in " ".join(c["argv"])]
        self.assertEqual(len(links), 6)
        self.assertIn("repos/acme/demo/issues/100/sub_issues", links[0])
        self.assertIn("sub_issue_id=5101", links[0])   # database id of issue #101, not its number
        parent_body = [c for c in self.calls() if c["argv"][:2] == ["issue", "create"]][0]["body"]
        self.assertIn("Tracked as sub-issues", parent_body)

    def test_issue_sub_mode_when_parallel_task(self):
        (self.spec / "tasks.md").write_text(tasks_md(2, parallel=True))
        out = json.loads(self.run_flow("issue", "docs/specs/0001-export-csv").stdout)
        self.assertEqual(out["mode"], "sub")

    def test_issue_resumes_after_partial_failure_without_duplicates(self):
        (self.spec / "tasks.md").write_text(tasks_md(6))
        # 1st create = parent #100, 2nd = T1 #101, 3rd (T2) fails
        res = self.run_flow("issue", "docs/specs/0001-export-csv", env={"FAKE_GH_FAIL_CREATE_AT": "3"}, ok=False)
        self.assertNotEqual(res.returncode, 0)
        state = json.loads((self.spec / ".github-flow.json").read_text())
        self.assertEqual(state["issue"], 100)
        self.assertEqual([s["task"] for s in state["sub_issues"]], ["T1"])
        # rerun resumes: no second parent, remaining sub-issues created and linked
        out = json.loads(self.run_flow("issue", "docs/specs/0001-export-csv").stdout)
        self.assertEqual(out["issue"], 100)
        self.assertEqual([s["task"] for s in out["sub_issues"]], [f"T{i}" for i in range(1, 7)])
        titles = [c["argv"][3] for c in self.calls() if c["argv"][:2] == ["issue", "create"]]
        self.assertEqual(sum(1 for x in titles if x == "Export invoices as CSV"), 1)
        links = [c for c in self.calls() if "sub_issues" in " ".join(c["argv"])]
        self.assertEqual(len(links), 6)
        self.assertTrue((self.repo / "docs/specs/100-export-csv").is_dir())

    def test_issue_refuses_when_already_complete(self):
        self.run_flow("issue", "docs/specs/0001-export-csv")
        res = self.run_flow("issue", "docs/specs/100-export-csv", ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("already exists", res.stderr)

    def test_issue_refuses_spec_without_acs(self):
        (self.spec / "spec.md").write_text("# Spec 1: Nothing\n\n## Problem\nx\n")
        res = self.run_flow("issue", "docs/specs/0001-export-csv", ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("no acceptance criteria", res.stderr)

    def test_branch_linked_to_issue(self):
        self.run_flow("issue", "docs/specs/0001-export-csv")
        out = json.loads(self.run_flow("branch", "docs/specs/100-export-csv").stdout)
        self.assertEqual(out["branch"], "feat/100-export-csv")
        dev = [c["argv"] for c in self.calls() if c["argv"][:2] == ["issue", "develop"]][0]
        self.assertEqual(dev, ["issue", "develop", "100", "--name", "feat/100-export-csv", "--base", "main",
                               "--checkout"])
        self.assertIn("feat/100-export-csv", (self.repo / "docs/specs/100-export-csv/status.md").read_text())

    def test_branch_from_issue_number_and_fix_type(self):
        out = json.loads(self.run_flow("branch", "42", "--type", "fix").stdout)
        self.assertEqual(out["branch"], "fix/42-export-invoices-as-csv")

    def test_pr_closes_issue_and_leaves_auto_merge_off_until_the_review(self):
        (self.spec / "tasks.md").write_text(tasks_md(6))
        self.run_flow("issue", "docs/specs/0001-export-csv")
        out = json.loads(self.run_flow("pr", "docs/specs/100-export-csv", "--scope", "billing").stdout)
        self.assertEqual(out["title"], "feat(billing): export invoices as CSV")
        self.assertFalse(out["auto_merge"])
        self.assertIn("agent review", out["next"])
        self.assertEqual([c for c in self.calls() if c["argv"][:2] == ["pr", "merge"]], [])
        create = [c for c in self.calls() if c["argv"][:2] == ["pr", "create"]][0]
        self.assertIn("Closes #100", create["body"])
        self.assertIn("Closes #101", create["body"])          # sub-issues closed too
        self.assertIn("| TC2 | AC1.1 | integration |", create["body"])
        self.assertIn("## Risk and rollback", create["body"])  # template tail kept

    def test_pr_title_keeps_proper_noun_casing(self):
        (self.spec / "spec.md").write_text(SPEC.replace("Export invoices as CSV", "GitHub-native export"))
        self.run_flow("issue", "docs/specs/0001-export-csv")
        out = json.loads(self.run_flow("pr", "docs/specs/100-export-csv", "--no-auto-merge").stdout)
        self.assertEqual(out["title"], "feat: GitHub-native export")

    def test_branch_type_carries_into_pr_title(self):          # #9: --type fix produced a feat: title
        self.run_flow("issue", "docs/specs/0001-export-csv")
        self.run_flow("branch", "docs/specs/100-export-csv", "--type", "fix")
        out = json.loads(self.run_flow("pr", "docs/specs/100-export-csv", "--no-auto-merge").stdout)
        self.assertTrue(out["title"].startswith("fix: "), out["title"])

    def test_pr_uses_repo_template(self):
        (self.repo / ".github").mkdir()
        (self.repo / ".github/pull_request_template.md").write_text(
            "## Summary\n<x>\n\n## Custom section\nkeep me\n")
        self.run_flow("issue", "docs/specs/0001-export-csv")
        self.run_flow("pr", "docs/specs/100-export-csv")
        body = [c for c in self.calls() if c["argv"][:2] == ["pr", "create"]][0]["body"]
        self.assertIn("keep me", body)
        self.assertNotIn("<x>", body)

    def merges(self):
        return [c["argv"] for c in self.calls() if c["argv"][:2] == ["pr", "merge"]]

    def test_automerge_runs_after_an_agent_review_of_the_head_commit(self):
        out = json.loads(self.run_flow("automerge", "7", env=REVIEWED).stdout)
        self.assertTrue(out["auto_merge"])
        self.assertEqual(self.merges(), [["pr", "merge", "7", "--auto", "--squash", "--delete-branch",
                                          "--match-head-commit", "abc123"]])

    def test_automerge_refuses_without_a_valid_agent_review(self):
        cases = {
            "no agent review": [],
            "no agent review ": [agent_review(marker=False)],               # an ordinary comment
            "not trusted": [agent_review(association="NONE")],              # a stranger on a public repo
            "no agent review  ": [agent_review(state="PENDING")],           # not submitted yet
            "no agent review   ": [dict(agent_review(), body=agent_review()["body"] + "\n\nBlocker: do not merge")],
            "older commit": [agent_review(commit="old999")],
            "requests changes": [agent_review(), agent_review("request-changes")],
            "requests changes ": [agent_review("request-changes"), agent_review()],   # needs a new commit
            "requests changes  ": [dict(agent_review("request-changes"),              # quotes another mark
                                        body=agent_review()["body"] + agent_review("request-changes")["body"])],
            "a person requested changes": [agent_review(), agent_review(marker=False, state="CHANGES_REQUESTED",
                                                                       login="ana")],
        }
        for reason, reviews in cases.items():
            with self.subTest(reason=reason):
                res = self.run_flow("automerge", "7", env={"FAKE_GH_REVIEWS": json.dumps(reviews)}, ok=False)
                self.assertEqual(res.returncode, 2)
                self.assertIn(reason.strip(), res.stderr)
        self.assertEqual(self.merges(), [])

    def test_automerge_accepts_a_new_review_after_changes_were_requested(self):
        reviews = [agent_review("request-changes", commit="old999"), agent_review()]
        self.run_flow("automerge", "7", env={"FAKE_GH_REVIEWS": json.dumps(reviews)})
        self.assertEqual(len(self.merges()), 1)

    def test_automerge_trusts_members_and_collaborators(self):
        for association in ("MEMBER", "COLLABORATOR"):
            self.run_flow("automerge", "7", env={"FAKE_GH_REVIEWS": json.dumps([agent_review(association=association)])})
        self.assertEqual(len(self.merges()), 2)

    def test_automerge_runs_once_a_person_withdraws_the_requested_changes(self):
        for later in ("APPROVED", "DISMISSED"):
            person = [agent_review(marker=False, state=s, login="ana") for s in ("CHANGES_REQUESTED", later, "COMMENTED")]
            self.run_flow("automerge", "7", env={"FAKE_GH_REVIEWS": json.dumps([agent_review(), *person])})
        self.assertEqual(len(self.merges()), 2)

    def test_automerge_refuses_a_closed_pr_and_a_url(self):
        res = self.run_flow("automerge", "7", env=dict(REVIEWED, FAKE_GH_PR_STATE="MERGED"), ok=False)
        self.assertIn("merged", res.stderr)
        res = self.run_flow("automerge", "https://github.com/acme/demo/pull/7", env=REVIEWED, ok=False)
        self.assertIn("PR number", res.stderr)
        self.assertNotIn("Traceback", res.stderr)
        self.assertEqual(self.merges(), [])

    def test_automerge_dry_run_shows_the_merge_command(self):
        self.assertIn("pr merge 7 --auto", self.run_flow("automerge", "7", "--dry-run").stdout)

    def test_automerge_refuses_when_the_reviews_cannot_be_read(self):
        res = self.run_flow("automerge", "7", env=dict(REVIEWED, FAKE_GH_VIEW_FAIL="1"), ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertEqual(self.merges(), [])

    def test_automerge_reports_when_github_refuses(self):
        res = self.run_flow("automerge", "7", env=dict(REVIEWED, FAKE_GH_AUTOMERGE_FAIL="1"))
        self.assertFalse(json.loads(res.stdout)["auto_merge"])
        self.assertIn("could not enable auto-merge", res.stderr)

    def test_review_of_another_commit_is_not_posted(self):
        report = self.repo / "review.md"
        report.write_text("fine")
        res = self.run_flow("review", "7", "--file", str(report), "--event", "comment", "--commit", "old999", ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("abc123", res.stderr)
        res = self.run_flow("review", "7", "--file", str(report), "--event", "comment", "--commit", "abc12", ok=False)
        self.assertIn("full SHA", res.stderr)
        self.assertEqual(self.posts(), [])
        self.run_flow("review", "7", "--file", str(report), "--event", "comment", "--commit", "abc123")
        self.assertIn("commit_id=abc123", self.posts()[0]["argv"])     # pinned: a push meanwhile outdates it

    def test_review_reports_why_github_refused(self):
        report = self.repo / "review.md"
        report.write_text("fine")
        res = self.run_flow("review", "7", "--file", str(report), "--event", "comment", "--commit", "abc123",
                            env={"FAKE_GH_REVIEW_FAIL": "1"}, ok=False)
        self.assertIn("not part of the pull request", res.stderr)     # GitHub gives the reason on stdout

    def test_review_needs_the_verdict_and_the_reviewed_commit(self):
        report = self.repo / "review.md"
        report.write_text("fine")
        for given, missing in ((("--event", "comment"), "--commit"), (("--commit", "abc123"), "--event")):
            res = self.run_flow("review", "7", "--file", str(report), *given, ok=False)
            self.assertIn(missing, res.stderr)
        self.assertEqual(self.posts(), [])

    def posts(self):
        return [c for c in self.calls() if c["argv"][0] == "api" and c["argv"][1].endswith("/pulls/7/reviews")]

    def status(self, *reviews, **env):
        return json.loads(self.run_flow("status", "7", env={"FAKE_GH_REVIEWS": json.dumps(reviews), **env}).stdout)

    def test_status_never_suggests_a_push_while_auto_merge_is_on(self):
        person = agent_review(marker=False, state="CHANGES_REQUESTED", login="ana")
        for people, env in (([], {"FAKE_GH_CODEQL": "FAILURE"}), ([person], {"FAKE_GH_REVIEW": "CHANGES_REQUESTED"})):
            for commit in ("abc123", "old999"):
                with self.subTest(env=env, commit=commit):
                    out = self.status(agent_review(commit=commit), *people, **env)
                    self.assertIn("--disable-auto", out["next"])
                    self.assertIn("reviewer agent", out["next"])
            out = self.status(agent_review(), *people, FAKE_GH_NO_AUTO="1", **env)
            self.assertNotIn("--disable-auto", out["next"])

    def test_status_warns_when_auto_merge_would_merge_unreviewed_commits(self):
        for env in ({}, {"FAKE_GH_CODEQL": "FAILURE"}, {"FAKE_GH_MERGE_STATE": "BEHIND"}):
            with self.subTest(env=env):
                out = self.status(agent_review(commit="old999"), **env)
                self.assertIn("auto-merge is on", out["warning"])
                self.assertIn("update-branch", out["warning"])          # the one allowed exception
                self.assertNotIn("warning", self.status(agent_review(), **env))
                self.assertNotIn("warning", self.status(agent_review(commit="old999"), FAKE_GH_NO_AUTO="1", **env))

    def test_status_enables_auto_merge_before_rebasing_a_reviewed_pr(self):
        behind = {"FAKE_GH_MERGE_STATE": "BEHIND"}
        nxt = self.status(agent_review(), FAKE_GH_NO_AUTO="1", **behind)["next"]
        self.assertLess(nxt.index("automerge 7"), nxt.index("update-branch"))
        self.assertNotIn("automerge 7", self.status(agent_review(), **behind)["next"])
        nxt = self.status(agent_review("request-changes"), FAKE_GH_NO_AUTO="1", **behind)["next"]
        self.assertIn("fix the agent review's findings", nxt)

    def test_status_of_a_closed_pr_asks_for_nothing(self):
        self.assertIn("closed", self.status(FAKE_GH_PR_STATE="CLOSED")["next"])

    def test_status_asks_for_the_agent_review_first(self):
        for reviews, state, hint in (([], "missing", "reviewer agent"),
                                     ([agent_review(commit="old999")], "outdated", "--disable-auto"),
                                     ([agent_review("request-changes")], "changes_requested", "fix")):
            out = json.loads(self.run_flow("status", "7", env={
                "FAKE_GH_REVIEW": "APPROVED", "FAKE_GH_REVIEWS": json.dumps(reviews)}).stdout)
            self.assertEqual(out["agent_review"], state)
            self.assertIn(hint, out["next"])
        out = json.loads(self.run_flow("status", "7", env=dict(REVIEWED, FAKE_GH_REVIEW="APPROVED",
                                                               FAKE_GH_NO_AUTO="1")).stdout)
        self.assertEqual(out["agent_review"], "done")
        self.assertIn("gh_flow.py automerge 7", out["next"])

    def test_review_never_approves(self):
        report = self.repo / "review.md"
        report.write_text("Verdict: request changes")
        res = self.run_flow("review", "7", "--file", str(report), "--event", "approve", "--commit", "abc123",
                            ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("never approve", res.stderr)
        self.run_flow("review", "7", "--file", str(report), "--event", "request-changes", "--commit", "abc123")
        rv = self.posts()[0]
        self.assertIn("<!-- factory-agent-review verdict=request-changes -->", rv["body"])

    def test_requested_changes_are_posted_as_a_comment_with_a_banner(self):
        report = self.repo / "review.md"
        report.write_text("Major: something")
        res = self.run_flow("review", "7", "--file", str(report), "--event", "request-changes", "--commit", "abc123")
        self.assertEqual(json.loads(res.stdout)["event"], "request-changes")
        posted = self.posts()[-1]
        self.assertIn("event=COMMENT", posted["argv"])    # a formal request could never be lifted by an agent
        self.assertTrue(posted["body"].startswith("> **Verdict: request changes.**"))
        self.assertIn("Major: something", posted["body"])
        self.assertIn("<!-- factory-agent-review verdict=request-changes -->", posted["body"])

    def test_status_hints_for_every_state(self):
        """No hint may lead to an unreviewed merge while auto-merge is on, and none may loop."""
        reviews = {"missing": [], "untrusted": [agent_review(association="NONE")],
                   "outdated": [agent_review(commit="old999")],
                   "changes_requested": [agent_review("request-changes")], "done": [agent_review()]}
        cases = itertools.product(reviews, (True, False), ("BLOCKED", "BEHIND", "DIRTY", "FAILING"), ("0", "1"))
        for agent, auto, merge, approvals in cases:
            with self.subTest(agent=agent, auto=auto, merge=merge, approvals=approvals):
                env = {"FAKE_GH_MERGE_STATE": merge, "FAKE_GH_APPROVALS": approvals, "FAKE_GH_REVIEW": ""}
                if merge == "FAILING":
                    env["FAKE_GH_CODEQL"] = "FAILURE"
                if not auto:
                    env["FAKE_GH_NO_AUTO"] = "1"
                out = self.status(*reviews[agent], **env)
                nxt, warning = out["next"], out.get("warning", "")
                self.assertEqual(out["agent_review"], agent)
                needs_push = merge in ("DIRTY", "FAILING") or agent == "changes_requested"
                self.assertEqual("--disable-auto" in nxt, auto and (needs_push or agent != "done"))
                self.assertEqual("auto-merge is on but" in warning, auto and agent != "done")
                if needs_push or agent != "done":
                    self.assertIn("reviewer agent", nxt)
                # A re-run alone can complete the merge, so only a reviewed commit may get that advice.
                self.assertEqual("gh run rerun" in nxt, merge == "FAILING" and agent == "done")
                old_request = agent_review(commit="old999", marker=False, state="CHANGES_REQUESTED", login="ana")
                with_request = self.status(old_request, *reviews[agent], **env)["next"]
                self.assertEqual("reviewer agent" in with_request, merge == "FAILING" or agent != "done")
                if merge == "BEHIND" and agent == "outdated" and auto:
                    self.assertLess(nxt.index("--disable-auto"), nxt.index("run `gh pr update-branch"))
                if not auto and approvals == "0" and agent == "done" and not needs_push:
                    self.assertIn("ask the owner", nxt)

    def test_status_checks_unreadable_rules_before_auto_merge(self):
        nxt = self.status(agent_review(), FAKE_GH_NO_AUTO="1", FAKE_GH_MERGE_STATE="BEHIND", FAKE_GH_REVIEW="",
                          FAKE_GH_RULES_FAIL="1")["next"]
        self.assertLess(nxt.index("check the approval rules"), nxt.index("automerge 7"))

    def test_status_of_a_draft_says_to_mark_it_ready(self):
        for merge in ("BLOCKED", "BEHIND"):
            nxt = self.status(agent_review(), FAKE_GH_NO_AUTO="1", FAKE_GH_DRAFT="1", FAKE_GH_MERGE_STATE=merge)["next"]
            self.assertIn("gh pr ready 7", nxt)
            self.assertNotIn("automerge", nxt)

    def test_status_handles_changes_requested_by_people(self):
        def person(commit="abc123", association="MEMBER", marker=False):
            return agent_review(commit=commit, association=association, marker=marker, state="CHANGES_REQUESTED",
                                login="ana")
        self.assertIn("push", self.status(agent_review(), person())["next"])
        nxt = self.status(person("old999"), agent_review())["next"]     # addressed and reviewed: do not loop
        self.assertIn("review the current commit", nxt)
        self.assertIn("--disable-auto", nxt)
        self.assertNotIn("reviewer agent", nxt)
        # A formal request left by an agent account, which only GitHub's own decision reports.
        nxt = self.status(person("old999", marker=True), agent_review(), FAKE_GH_REVIEW="CHANGES_REQUESTED")["next"]
        self.assertIn("dismiss", nxt)
        for ignored in (person(association="NONE"), person("old999", marker=True)):
            self.assertEqual(self.status(agent_review(), ignored)["next"], "waiting for human approval")

    def test_status_next_step(self):
        out = json.loads(self.run_flow("status", "7", env=REVIEWED).stdout)
        self.assertEqual(out["next"], "waiting for human approval")
        out = json.loads(self.run_flow("status", "7", env={"FAKE_GH_CODEQL": "FAILURE"}).stdout)
        self.assertEqual(out["failing"], ["codeql"])
        out = json.loads(self.run_flow("status", "7", env=dict(REVIEWED, FAKE_GH_REVIEW="APPROVED")).stdout)
        self.assertIn("auto-merge will merge", out["next"])

    # TC54
    def test_status_warns_when_no_approval_required(self):
        none = {**REVIEWED, "FAKE_GH_APPROVALS": "0", "FAKE_GH_REVIEW": ""}  # GitHub returns "" when none is required
        out = json.loads(self.run_flow("status", "7", env=none).stdout)
        self.assertEqual((out["approval_required"], out["review"]), (False, "NOT_REQUIRED"))
        self.assertIn("0 approvals", out["warning"])
        self.assertIn("merge without human approval", out["next"])
        self.assertNotIn("waiting for human approval", out["next"])
        rules = [c["argv"] for c in self.calls() if c["argv"][0] == "api"]
        self.assertEqual(rules, [["api", "repos/{owner}/{repo}/rules/branches/main"]])
        out = json.loads(self.run_flow("status", "7", env=dict(none, FAKE_GH_CODEQL="FAILURE")).stdout)
        self.assertIn("fix failing checks", out["next"])

    # TC55
    def test_pr_warns_when_no_approval_required(self):
        out = json.loads(self.run_flow("issue", "docs/specs/0001-export-csv").stdout)
        self.assertEqual(out["issue"], 100)
        res = self.run_flow("pr", "docs/specs/100-export-csv",
                            env={"FAKE_GH_APPROVALS": "0", "FAKE_GH_REVIEW": ""})
        out = json.loads(res.stdout)
        self.assertEqual((out["approval_required"], out["auto_merge"]), (False, False))
        self.assertIn("0 approvals", out["warning"])

    # TC56
    def test_status_waits_when_rules_or_review_decision_require_approval(self):
        for env in ({"FAKE_GH_APPROVALS": "1", "FAKE_GH_REVIEW": ""},
                    {"FAKE_GH_APPROVALS": "0", "FAKE_GH_REVIEW": "REVIEW_REQUIRED"}):
            out = json.loads(self.run_flow("status", "7", env={**REVIEWED, **env}).stdout)
            self.assertEqual((out["approval_required"], out["next"]), (True, "waiting for human approval"), env)
            self.assertNotIn("warning", out)

    # TC57
    def test_rules_lookup_failure_falls_back_to_review_decision(self):
        res = self.run_flow("status", "7", env=dict(REVIEWED, FAKE_GH_RULES_FAIL="1"))
        self.assertEqual(json.loads(res.stdout)["next"], "waiting for human approval")
        self.assertIn("could not read the branch rules", res.stderr)

    # TC68
    def test_pr_survives_a_failed_view_and_records_the_pr(self):
        self.run_flow("issue", "docs/specs/0001-export-csv")
        out = json.loads(self.run_flow("pr", "docs/specs/100-export-csv",
                                       env={"FAKE_GH_VIEW_FAIL": "1", "FAKE_GH_APPROVALS": "0"}).stdout)
        self.assertEqual((out["pr"], out["auto_merge"], out["approval_required"]), (7, False, None))
        self.assertIn("could not confirm", out["warning"])
        state = json.loads((self.repo / "docs/specs/100-export-csv/.github-flow.json").read_text())
        self.assertEqual(state["pr"], 7)

    # TC69
    def test_unread_rules_are_not_reported_as_0_approvals(self):
        out = json.loads(self.run_flow("status", "7",
                                       env={"FAKE_GH_RULES_FAIL": "1", "FAKE_GH_REVIEW": ""}).stdout)
        self.assertEqual((out["approval_required"], out["review"]), (None, "UNKNOWN"))
        self.assertIn("could not confirm", out["warning"])
        self.assertNotIn("0 approvals", out["warning"])
        self.assertNotIn("waiting for human approval", out["next"])

    # TC70
    def test_warning_does_not_claim_auto_merge_when_it_is_off(self):
        self.run_flow("issue", "docs/specs/0001-export-csv")
        out = json.loads(self.run_flow("pr", "docs/specs/100-export-csv", "--no-auto-merge",
                                       env={"FAKE_GH_APPROVALS": "0", "FAKE_GH_REVIEW": ""}).stdout)
        self.assertIn("0 approvals", out["warning"])
        self.assertNotIn("auto-merge will merge", out["warning"])

    def test_status_behind_suggests_update_branch(self):
        out = json.loads(self.run_flow("status", "7", env={"FAKE_GH_REVIEW": "APPROVED",
                                                           "FAKE_GH_MERGE_STATE": "BEHIND"}).stdout)
        self.assertIn("gh pr update-branch 7 --rebase", out["next"])
        self.assertIn("workflow", out["next"])

    def test_dry_run_calls_nothing(self):
        (self.spec / "tasks.md").write_text(tasks_md(6))
        res = self.run_flow("--dry-run", "issue", "docs/specs/0001-export-csv")
        self.assertIn("+ gh issue create", res.stdout)
        self.assertIn("sub_issues", res.stdout)
        self.assertEqual(self.calls(), [])
        self.assertTrue(self.spec.exists())                    # nothing renamed


if __name__ == "__main__":
    unittest.main()
