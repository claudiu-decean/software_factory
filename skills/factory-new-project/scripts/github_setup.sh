#!/usr/bin/env bash
# Create the GitHub repo and enable security features + branch protection.
# Requires: gh (authenticated: `gh auth login`), git. Run from the project root.
#
#   github_setup.sh --repo owner/name [--visibility private|public|internal] [--dry-run]
#
# Every step is idempotent and prints what it does. Features that need GitHub
# Advanced Security / Code Security on private repos produce a warning, not a failure.
set -euo pipefail

REPO="" VISIBILITY="private" DRY_RUN=0
REQUIRED_CHECKS=("ci" "analyze (CODEQL_LANG)" "dependency-review" "gitleaks" "conventional-title")

usage() { sed -n '2,8p' "$0"; exit "${1:-0}"; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO="$2"; shift 2 ;;
    --visibility) VISIBILITY="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown arg: $1" >&2; usage 1 ;;
  esac
done
[[ -n "$REPO" ]] || { echo "--repo owner/name is required" >&2; usage 1; }

run() {
  echo "+ $*"
  [[ $DRY_RUN -eq 1 ]] && return 0
  "$@"
}
soft() {  # run, but only warn on failure (plan/feature not available)
  echo "+ $*"
  [[ $DRY_RUN -eq 1 ]] && return 0
  "$@" >/dev/null 2>&1 || echo "  ! warning: step failed (feature may need GitHub Advanced Security or admin rights)"
}

if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI not found. Install and authenticate first:"
  echo "  brew install gh   # or see https://cli.github.com"
  echo "  gh auth login"
  [[ $DRY_RUN -eq 1 ]] || exit 1
elif [[ $DRY_RUN -eq 0 ]]; then
  gh auth status >/dev/null 2>&1 || { echo "gh is not authenticated: run 'gh auth login'" >&2; exit 1; }
fi

# Resolve the CodeQL check name from the workflow (job name includes the language).
lang=$(sed -n 's/^ *languages: *//p' .github/workflows/codeql.yml 2>/dev/null | tr -d '"' | head -1)
REQUIRED_CHECKS=("${REQUIRED_CHECKS[@]/CODEQL_LANG/${lang:-unknown}}")

echo "== 1. Create repository and push main"
if [[ $DRY_RUN -eq 0 ]] && gh repo view "$REPO" >/dev/null 2>&1; then
  echo "  repo exists, skipping create"
else
  run gh repo create "$REPO" "--$VISIBILITY" --source . --remote origin --push \
    --description "$(sed -n '3p' README.md 2>/dev/null || true)"
fi

echo "== 2. Repository settings (squash-only merges, auto-delete branches)"
run gh api -X PATCH "repos/$REPO" \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -F delete_branch_on_merge=true -F allow_auto_merge=true \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY

echo "== 3. Allow Actions to open PRs (needed by release-please)"
run gh api -X PUT "repos/$REPO/actions/permissions/workflow" \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true

echo "== 4. Security features"
soft gh api -X PUT "repos/$REPO/vulnerability-alerts"
soft gh api -X PUT "repos/$REPO/automated-security-fixes"
soft gh api -X PUT "repos/$REPO/private-vulnerability-reporting"
soft gh api -X PATCH "repos/$REPO" --input - <<'JSON'
{"security_and_analysis": {
  "secret_scanning": {"status": "enabled"},
  "secret_scanning_push_protection": {"status": "enabled"}
}}
JSON

echo "== 5. Ruleset protecting main"
checks_json=$(printf '{"context":"%s"},' "${REQUIRED_CHECKS[@]}"); checks_json="[${checks_json%,}]"
ruleset=$(cat <<JSON
{
  "name": "protect-main",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "required_linear_history"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 1,
      "dismiss_stale_reviews_on_push": true,
      "require_code_owner_review": true,
      "require_last_push_approval": false,
      "required_review_thread_resolution": true
    }},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": true,
      "required_status_checks": $checks_json
    }}
  ]
}
JSON
)
if [[ $DRY_RUN -eq 0 ]] && gh api "repos/$REPO/rulesets" -q '.[].name' 2>/dev/null | grep -qx protect-main; then
  echo "  ruleset protect-main exists, skipping"
else
  echo "+ gh api -X POST repos/$REPO/rulesets (protect-main; required checks: ${REQUIRED_CHECKS[*]})"
  if [[ $DRY_RUN -eq 0 ]]; then
    echo "$ruleset" | gh api -X POST "repos/$REPO/rulesets" --input - >/dev/null \
      || echo "  ! warning: ruleset failed (private repos on Free plans cannot use rulesets)"
  fi
fi

echo "== 6. Code scanning"
echo "  CodeQL runs via .github/workflows/codeql.yml (advanced setup). Keep GitHub's"
echo "  'default setup' disabled to avoid duplicate analyses."

echo
echo "Done. Open a first PR to verify all required checks report green:"
echo "  push a small branch, open its PR on GitHub, then: gh pr checks --watch"
