# Evals

One file per skill: trigger prompts, a non-trigger prompt, and an
expected-behavior checklist.

How to run (manual, per tool):
1. Install the factory into a scratch project (`scripts/install.sh --project <dir>`).
2. Start a fresh session in Claude Code / Codex / Copilot / Gemini.
3. Send each trigger prompt; confirm the skill loads (tool UI or `/skills`) and the
   checklist holds. Send the non-trigger prompt; confirm the skill does NOT load.
4. Record results in the PR that changes the skill. If triggering fails, improve the
   skill's `description` first.
