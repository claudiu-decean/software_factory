#!/usr/bin/env python3
"""Fake `gh` CLI for tests. Logs each call (argv + --body-file content) as JSON lines
to $FAKE_GH_LOG and returns canned output. Issue numbers count up from 100."""
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
entry = {"argv": args}
if "--body-file" in args:
    entry["body"] = Path(args[args.index("--body-file") + 1]).read_text()
elif args[-1].startswith("body=@"):
    entry["body"] = Path(args[-1][len("body=@"):]).read_text()
with open(os.environ["FAKE_GH_LOG"], "a") as f:
    f.write(json.dumps(entry) + "\n")

counter = Path(os.environ["FAKE_GH_LOG"] + ".counter")


def next_number() -> int:
    n = int(counter.read_text()) + 1 if counter.exists() else 100
    counter.write_text(str(n))
    return n


cmd = args[:2]
if cmd == ["repo", "view"]:
    print("acme/demo")
elif cmd == ["issue", "create"]:
    creates = Path(os.environ["FAKE_GH_LOG"] + ".creates")
    count = int(creates.read_text()) + 1 if creates.exists() else 1
    creates.write_text(str(count))
    if os.environ.get("FAKE_GH_FAIL_CREATE_AT") == str(count):
        print("HTTP 502: Bad Gateway", file=sys.stderr)
        sys.exit(1)
    print(f"https://github.com/acme/demo/issues/{next_number()}")
elif cmd == ["issue", "view"]:
    print("Export invoices as CSV")
elif cmd == ["issue", "develop"]:
    if os.environ.get("FAKE_GH_GIT"):           # behave like GitHub: create the branch on origin
        import subprocess
        name = args[args.index("--name") + 1]
        base = args[args.index("--base") + 1] if "--base" in args else "main"
        subprocess.run(["git", "fetch", "-q", "origin"], check=True)
        subprocess.run(["git", "push", "-q", "origin", f"origin/{base}:refs/heads/{name}"], check=True)
        if "--checkout" in args:
            subprocess.run(["git", "fetch", "-q", "origin"], check=True)
            subprocess.run(["git", "checkout", "-q", "-b", name, f"origin/{name}"], check=True)
elif args[0] == "api" and "/rules/branches/" in args[1]:
    if os.environ.get("FAKE_GH_RULES_FAIL"):
        print("HTTP 403: Resource not accessible", file=sys.stderr)
        sys.exit(1)
    print(json.dumps([{"type": "deletion"}, {"type": "pull_request", "parameters": {
        "required_approving_review_count": int(os.environ.get("FAKE_GH_APPROVALS", "1"))}}]))
elif args[0] == "api" and args[1].endswith("/reviews"):
    if os.environ.get("FAKE_GH_REVIEW_FAIL"):
        print('{"message":"Unprocessable Entity","errors":["commit_id is not part of the pull request"]}')
        print("gh: Unprocessable Entity (HTTP 422)", file=sys.stderr)
        sys.exit(1)
    if "event=COMMENT" not in args:
        # As GitHub does it: the reason is on stdout only.
        print('{"message":"Unprocessable Entity","errors":["Review Can not request changes on your own pull '
              'request"],"status":"422"}')
        print("gh: Unprocessable Entity (HTTP 422)", file=sys.stderr)
        sys.exit(1)
    print("{}")
elif args[0] == "api" and "--jq" in args:
    print(5000 + int(args[1].rsplit("/", 1)[1]))      # database id
elif args[0] == "api":
    print("{}")
elif cmd == ["pr", "create"]:
    print("https://github.com/acme/demo/pull/7")
elif cmd == ["pr", "merge"]:
    if os.environ.get("FAKE_GH_AUTOMERGE_FAIL"):
        print("auto-merge is not allowed for this repository", file=sys.stderr)
        sys.exit(1)
elif cmd == ["pr", "list"]:
    print(os.environ.get("FAKE_GH_PR_FOR_BRANCH", "7"))
elif cmd == ["pr", "view"] and "headRefName" in " ".join(args):
    print(json.dumps({"number": 7, "state": os.environ.get("FAKE_GH_PR_STATE", "OPEN"),
                      "headRefName": os.environ.get("FAKE_GH_HEAD", "feat/4-worktrees")}))
elif cmd == ["pr", "view"] and os.environ.get("FAKE_GH_VIEW_FAIL"):
    print("HTTP 502: Bad Gateway", file=sys.stderr)
    sys.exit(1)
elif cmd == ["pr", "view"] and args[-1] == ".headRefOid":
    print("abc123")
elif cmd == ["pr", "view"]:
    print(json.dumps({
        "number": 7, "url": "https://github.com/acme/demo/pull/7", "state": os.environ.get("FAKE_GH_PR_STATE", "OPEN"), "isDraft": bool(os.environ.get("FAKE_GH_DRAFT")), "baseRefName": "main",
        "reviewDecision": os.environ.get("FAKE_GH_REVIEW", "REVIEW_REQUIRED"), "mergeStateStatus": os.environ.get("FAKE_GH_MERGE_STATE", "BLOCKED"),
        "autoMergeRequest": None if os.environ.get("FAKE_GH_NO_AUTO") else {"mergeMethod": "SQUASH"},
        "headRefOid": "abc123", "reviews": json.loads(os.environ.get("FAKE_GH_REVIEWS", "[]")),
        "statusCheckRollup": [{"name": "ci", "conclusion": "SUCCESS"},
                              {"name": "codeql", "conclusion": os.environ.get("FAKE_GH_CODEQL", "SUCCESS")}],
    }))
else:
    print(f"fake gh: unhandled {args}", file=sys.stderr)
    sys.exit(3)
