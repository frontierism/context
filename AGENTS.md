# Agent context

- Use the shared `SKILL.md` format in `skills/`. Preserve Claude Code frontmatter and Codex invocation metadata when editing a skill. Keep helpers and references with the workflows that use them.
- Put native Claude Code plugins in `mods/` and portable user settings in `claude/`. Keep credentials, app state, and work-specific checkout details local.
- Edit the workspace's shared guidance in `instructions/AGENTS.md`. Use `./install.sh --check` to verify discovery paths and `python3 -m unittest discover -s tests` to exercise the installer against a temporary home.
- Follow the organization guidance in `../AGENTS.md` when this repo is checked out inside the Frontierism workspace.
