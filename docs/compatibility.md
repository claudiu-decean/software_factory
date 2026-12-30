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
- **Copilot duplicates.** Copilot reads both `.claude/skills/` and
  `.agents/skills/`. If you install for Claude and Copilot in one repo, it
  may list each skill twice. The content is identical, so this is harmless.
  To avoid it, install with `--tools codex,copilot,gemini` and point Claude
  at `.agents/skills` with a symlink: `ln -s ../.agents/skills .claude/skills`.
- **Claude Code does not read `.agents/skills/`** (open feature requests
  exist). That is why the installer writes both locations.
- **Codex skill descriptions.** Recent Codex versions may leave skill
  descriptions out of the initial prompt. Explicit invocation
  (`$skill-name`) always works.
- **Gemini subagents** are enabled by default (disable with
  `experimental.enableAgents: false`).
- **Copilot custom agents on GitHub.com** ignore `model`, `argument-hint`,
  and `handoffs`.

## Sources
- Agent Skills specification: https://agentskills.io/specification
- Claude Code skills: https://code.claude.com/docs/en/skills · subagents: https://code.claude.com/docs/en/sub-agents
- Codex skills: https://developers.openai.com/codex/skills · subagents: https://learn.chatgpt.com/docs/agent-configuration/subagents · custom prompts (deprecated): https://developers.openai.com/codex/custom-prompts
- Copilot skills: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills · custom agents: https://docs.github.com/en/copilot/reference/custom-agents-configuration
- Gemini CLI skills: https://geminicli.com/docs/cli/skills/ · subagents: https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md
- AGENTS.md: https://agents.md
