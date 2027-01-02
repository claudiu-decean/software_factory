# Tool compatibility matrix

Verified against public docs as of **December 2026**. Agent tools change
fast, so re-check this page when a tool releases a major version, and update
`scripts/sync.py` and `scripts/install.sh` to match.

## Where each tool looks

| Capability | Claude Code | OpenAI Codex | GitHub Copilot (CLI, cloud agent, VS Code) | Gemini CLI |
|---|---|---|---|---|
| **Skills** (`SKILL.md`), project | `.claude/skills/` | `.agents/skills/` (cwd → repo root) | `.github/skills/`, `.claude/skills/`, `.agents/skills/` | `.gemini/skills/`, `.agents/skills/` (alias wins) |
| **Skills**, user | `~/.claude/skills/` | `~/.agents/skills/` | `~/.copilot/skills/`, `~/.agents/skills/`, `~/.claude/skills/` | `~/.gemini/skills/`, `~/.agents/skills/` |
| **Subagents / custom agents** | `.claude/agents/*.md` (`~/.claude/agents/`) | `.codex/agents/*.toml` (`~/.codex/agents/`) | `.github/agents/*.agent.md` (`~/.copilot/agents/`) | `.gemini/agents/*.md` (`~/.gemini/agents/`) |
| **Slash commands / prompts** | `.claude/commands/*.md` (`$ARGUMENTS`) | Custom prompts **deprecated**: invoke skills (`$skill-name`) | `.github/prompts/*.prompt.md` (`${input:args}`, VS Code) | `.gemini/commands/*.toml` (`{{args}}`) |
| **Project instructions** | `CLAUDE.md` (we use `@AGENTS.md` import) | `AGENTS.md` (nearest wins) | `AGENTS.md`, `.github/copilot-instructions.md` | `GEMINI.md` (we use `@AGENTS.md` import) |
| **Flow guard hooks** (`PreToolUse`) | `.claude/settings.json` (`~/.claude/settings.json`) | git hooks only (`.pre-commit-config.yaml`) | git hooks only (`.pre-commit-config.yaml`) | `.agents/hooks.json` (`~/.gemini/config/hooks.json`, Antigravity) |

## How the factory maps to them
- **Skills** are written once in `skills/` and used unchanged by every tool.
  `install.sh` places them in `.claude/skills/` (Claude) and in the shared
  cross-tool folder `.agents/skills/` (Codex, Copilot, Gemini).
- **Agents** (`agents/*.md`) are rendered by `scripts/sync.py` into the four
  native formats. Read-only roles get least-privilege tool lists:
  - Claude: `tools: Read, Grep, Glob, Bash`
  - Copilot: `tools: ["read", "search", "execute"]`
  - Gemini: an explicit `tools:` list of read, search, and shell tools
  - Codex: its custom agents cannot narrow the sandbox per agent, so the
    restriction is stated in `developer_instructions`.
- **Commands** (`commands/*.md`) are rendered for Claude, Copilot, and
  Gemini. On Codex, use the skill directly (`$verify-code-review`) or `/skills`.

## Known quirks
- **Copilot duplicates.** Copilot reads `.github/skills/`, `.claude/skills/`,
  and `.agents/skills/`, and a skill with the same name in two of them is
  listed twice ([VS Code docs][vsc-skills]). Installing for Claude and
  Copilot in one repo therefore doubles the listing Copilot loads in every
  session. To avoid it, install with `--tools codex,copilot,gemini` and point
  Claude at `.agents/skills` with a symlink: `ln -s ../.agents/skills .claude/skills`.
- **Claude Code does not read `.agents/skills/`** (open feature requests
  exist). That is why the installer writes both locations.
- **Codex lists names only.** Since Codex CLI 0.176.0 the initial skill
  list holds only names and locations; descriptions are omitted unless
  `omit_skill_descriptions = false` is set under `[features]`. The list may
  use up to 2% of the context window (8,000 characters when the window is
  unknown; `skills.max_context_tokens` raises it). Over the limit, Codex
  shortens descriptions first, then omits skills with a warning
  ([Codex docs][codex-skills]). So skill **names** must be self-explanatory,
  and the generated `AGENTS.md` names `factory-workflow` and the stack
  skill. Explicit invocation (`$skill-name`) always works.
- **Claude Code's listing budget** is 1% of the model's context window, and
  each skill's `description` plus `when_to_use` is cut at 1,536 characters.
  When the listing overflows, it drops the descriptions of the least-used
  skills first. `skillListingBudgetFraction`,
  `SLASH_COMMAND_TOOL_CHAR_BUDGET`, and `skillListingMaxDescChars` change
  these limits ([Claude Code docs][claude-listing]).
- **Listing budgets.** The listing is loaded in every session, and Claude
  Code lists commands in it too (#24). `scripts/validate.py` warns above 140
  characters per skill description and fails above 200; agents aim for 120
  (max 160) and commands for 60 (max 90). Stack skills are tailored into
  each repo, so it checks two totals of skills plus commands: the global
  install (at most 5,200, leaving room for a second pack such as researcher)
  and the worst repo (every stack skill, at most 8,000). `install.sh`
  prints what Claude Code will load from every installed pack and warns
  above 8,000.
- **Gemini subagents** are enabled by default (disable with
  `experimental.enableAgents: false`).
- **Copilot custom agents on GitHub.com** ignore `model`, `argument-hint`,
  and `handoffs`.

## Sources
- Agent Skills specification: https://agentskills.io/specification
- Claude Code skills: https://code.claude.com/docs/en/skills · subagents: https://code.claude.com/docs/en/sub-agents
- Codex skills (listing budget, names-only default): https://learn.chatgpt.com/docs/build-skills (was developers.openai.com/codex/skills) · subagents: https://learn.chatgpt.com/docs/agent-configuration/subagents · custom prompts (deprecated): https://developers.openai.com/codex/custom-prompts
- Copilot skills: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills · VS Code skill locations and duplicates: https://code.visualstudio.com/docs/agent-customization/agent-skills · custom agents: https://docs.github.com/en/copilot/reference/custom-agents-configuration
- Gemini CLI skills: https://geminicli.com/docs/cli/skills/ · subagents: https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md
- AGENTS.md: https://agents.md
- Checked 2026-12-30.

[claude-listing]: https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short
[codex-skills]: https://learn.chatgpt.com/docs/build-skills
[vsc-skills]: https://code.visualstudio.com/docs/agent-customization/agent-skills
