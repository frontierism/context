# Claude Code settings

`settings.json` is the portable user configuration. The installer keeps
`~/.claude/settings.json` as a regular file because Claude Code writes it.
It links the status-line script and `cw` directly to this repo.

| Command | Purpose |
| --- | --- |
| `./claude/install.sh` | Link the scripts and create missing settings. |
| `./claude/install.sh --check` | Report differences without editing files. |
| `./claude/install.sh --push` | Apply saved settings and back up the previous copy. |
| `./claude/install.sh --pull` | Capture local settings for review before committing. |

Keep authentication, local settings overrides, and private hooks on the Mac.
The optional `memory-to-inbox.sh` hook runs when the private work setup has
installed it. Project settings for this checkout are in
[`.claude/settings.json`](../.claude/settings.json).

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
