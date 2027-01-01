# Agent context

Shared [skills](skills/README.md), [Claude Code mods](mods/README.md), and
[organization instructions](instructions/AGENTS.md) for Frontierism.

## Install

On a new Mac, run the [Mac provisioner](https://github.com/frontierism/setup/blob/main/provision/README.md#new-machine)
first. It supplies Claude Code and the `rust-analyzer` executable. The installer
below uses the Claude CLI to install the official Rust plugin for your user
account. The first install needs network access to the marketplace.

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

## Guide scopes

Keep shared Markdown guides next to `agent-context/memory/AGENTS.md` in the
private guide checkout. Give each workstream a directory with a short
`README.md` linking to the relevant topics. Choose the workstream by the
service being changed, even if several services share a repository.

`/learn <workstream>` limits the lessons proposed. `/audit-memory` accepts
workstream directories, paths like `payments/release` and unambiguous guide
names. Omit selectors for a full audit. Preview the selection without fetching
or scanning with `python3 skills/audit-memory/stale-refs.py --plan payments`.

The optional `agent-context/sources.json` in the private checkout maps each
workstream to repo names from the local `repos` setting. Each array filters
the history survey only. An empty array selects the entire repo.

```json
{
  "payments": { "api": [], "platform": ["services/payments"] },
  "search": { "platform": ["services/search"] }
}
```

Shared guides use all configured repos and the default `survey_paths`. Without
a source map every guide uses those defaults. Keep checkout paths and actual
project data out of this repository.
