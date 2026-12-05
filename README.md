# Agent context

Shared [skills](skills/README.md), [Claude Code mods](mods/README.md), and
[organization instructions](instructions/AGENTS.md) for Frontierism.

## Install

```sh
mkdir -p ~/Developer/frontierism
git clone https://github.com/frontierism/context.git ~/Developer/frontierism/context
cd ~/Developer/frontierism/context
./install.sh
./install.sh --check
```

The installer links each skill into Claude Code's `~/.claude/skills` and Codex's
`~/.agents/skills`. The native Claude Code plugins, `cw` worktree launcher,
and status line are linked from this checkout. Claude Code writes its user
settings as a normal file. If its existing settings differ, review the difference
and use `./claude/install.sh --push` to apply the saved copy with a backup.
See [Claude Code settings](claude/README.md) for details.

In the checkout layout above, the installer also links the parent folder's
`AGENTS.md` and `CLAUDE.md` and creates its `.codex-root` marker.
`CLAUDE.md` imports the same organization guidance that Codex reads. The
[Mac setup](https://github.com/frontierism/setup) configures Codex to use that
marker. Open a new agent session after installing.

## Update

Run `git pull --ff-only`, then `./install.sh` to register new skills and remove
broken links owned by this checkout. Existing links pick up updates to their
targets. Run `python3 -m unittest discover -s tests` to test the installer.

Workflows that use private work guides read `~/.config/frontierism/work-context.json`.
Keep this file in local backups. It records the guide checkout as `guide_repo`,
source checkout paths as `repos`, and optional audit filters and a Claude project
glob. The guides and the local hook that records lessons stay with the private
work setup.
Shared instructions and skills for Claude Code and Codex.
