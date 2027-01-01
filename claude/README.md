# Claude Code settings

`settings.json` is the portable user configuration. The installer keeps
`~/.claude/settings.json` as a regular file because Claude Code writes it.
It links the status-line script and `cw` directly to this repo.

| Command | Purpose |
| --- | --- |
| `./claude/install.sh` | Link the scripts, create missing settings and install the Rust plugin. |
| `./claude/install.sh --check` | Check links, settings and the installed plugin offline without editing files. |
| `./claude/install.sh --push` | Back up and apply saved settings, then install the Rust plugin if missing. |
| `./claude/install.sh --pull` | Capture local settings for review before committing. |

Keep authentication, local settings overrides, and private hooks on the Mac.
The optional `memory-to-inbox.sh` hook runs when the private work setup has
installed it. Project settings for this checkout are in
[`.claude/settings.json`](../.claude/settings.json).

On a new Mac, Rex may have already created a settings file containing only
its session-start hook. The installer backs up that file, keeps Rex's
session-naming choice and adds the saved settings. If the file has other
local changes, the installer reports the difference and leaves it untouched
until you review it and choose `--push`.

## Rust support

The [Mac provisioner](https://github.com/frontierism/setup/tree/main/provision)
installs Claude Code and uses rustup to install the `rust-analyzer` executable.
Once the user settings match this checkout, the context installer
runs `claude plugin install rust-analyzer-lsp@claude-plugins-official --scope user`
if needed. Run `./claude/install.sh` again to retry a failed download.

The check looks for a user installation in Claude's plugin registry and files
in its cache. A project-only installation or an enable flag alone won't pass.
To inspect the server that the plugin provides, run
`claude plugin details rust-analyzer-lsp@claude-plugins-official`.

## Worktrees with cw

```sh
cw                # new worktree and branch named wt-<date>-<time>
cw fix-login      # create or reopen the named worktree
cw fix-login -c   # pass additional arguments to Claude Code
```

Run `cw` anywhere inside a repository. It puts worktrees under
`.claude/worktrees/` in the main checkout, branches from its current HEAD, and
uses the name for both the Git branch and the Claude session. Close the session
and remove the worktree with `git worktree remove` when finished.
