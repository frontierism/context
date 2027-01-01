# Frontierism organization

`~/Developer/frontierism` is the local home for the [frontierism GitHub organization](https://github.com/frontierism). Give each independent project one GitHub repository and one matching checkout at `~/Developer/frontierism/<repo>`. Keep the organization folder itself outside Git. For new projects, create the GitHub repository in `frontierism` and clone it here.

`~/Developer/frontierism/AGENTS.md` is a symlink to `context/instructions/AGENTS.md`. Edit the [tracked file in `frontierism/context`](https://github.com/frontierism/context/blob/main/instructions/AGENTS.md), then commit and push from `~/Developer/frontierism/context`.

## New repositories

- Default to public visibility. Use private visibility when Siddharth explicitly requests it.
- Use GitHub's default Git object format, SHA-1. Let GitHub initialize new repositories or verify a local initialization with `git rev-parse --show-object-format`.
- Start each repo with GitHub's Rust `.gitignore` template, an MIT `LICENSE`, and a `README.md` that explains the project's purpose and how to use it. The GitHub CLI can initialize all three with `--gitignore Rust --license mit --add-readme`.
- Prefer Rust for new programming work unless Siddharth specifies another language. Follow the language and conventions of existing code when maintaining it.

## Working across repositories

- Codex may clone any GitHub repository needed for a task into `~/Developer/<org-name>/<repo-name>`. For a personal repository, use the owner's GitHub username in place of the organization.
- Check that `origin` points to the matching `frontierism/<repo>`. Check local changes before syncing, fetch upstream, and use fast-forward updates where possible.
- Use your judgment to commit and push authorized changes to the matching remote without asking for separate approval. Review the staged diff first and include only the intended files.
- Keep credentials, private account data, confidential work material, and local app state out of public commits. Use published identity details for commit metadata.
- Put shared repository guidance in `AGENTS.md` and have `CLAUDE.md` import it with `@AGENTS.md`. Keep shared skills in `frontierism/context` so Claude Code and Codex can use the same source.
- Codex may save useful chat artifacts in `~/Developer/frontierism/research` for future reference. Include only material suitable for public sharing.

## Personal tooling

- In Codex and ChatGPT Work, prefer the built-in browser. Use Chrome through the browser extension when Siddharth explicitly requests it or when a required signed-in session is only available there. Avoid controlling Chrome through native desktop automation unless explicitly requested, so Siddharth can continue working uninterrupted.
- Use Cursor or Grok Build for GUI editing and Vim for terminal and Git editing. Maintain the Mac configuration in `frontierism/setup`.
- Use Notion as the primary reading and editing workspace. Use Obsidian for explicitly requested local copies or tasks. Keep Notion hubs and nested collections in list views, and omit page icons on study pages and guides.
