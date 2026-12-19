---
name: learn
description: Save durable lessons from this session, and notes waiting in the agent-context inbox, into Sid's agent-context guides after he approves each change. Use only when Sid runs /learn or explicitly asks for it.
argument-hint: "[workstream or guide] [notes]"
disable-model-invocation: true
---

# Learn

Read `guide_repo` and `claude_project_glob` from the private `~/.config/frontierism/work-context.json`. The guides live in `agent-context/memory/` inside the guide repo. Read the shared `AGENTS.md` there, even when the session started outside that workspace. Nothing changes without Sid's approval.

Arguments: `$ARGUMENTS` (if that wasn't substituted, the text after the skill name in Sid's message). If they start with `audit`, the audit has its own skill: follow `~/Developer/frontierism/context/skills/audit-memory/SKILL.md` with the rest of the arguments instead.

A workstream name or `workstream/topic` narrows this run. Use the audit scanner’s `--plan` to resolve existing selectors and aliases. With no scope, classify each lesson separately. Leave unrelated or ambiguous notes in place. Use the request, changed paths and service to choose a workstream. The launch directory and a shared repo name can be misleading.

## 1. Gather candidates

- From this conversation: rules or corrections Sid gave, gotchas that cost time, procedures that worked, and guide lines that turned out wrong or missing.
- From `agent-context/inbox/` in the guide repo, read notes the hook saved when a Claude session tried to write auto memory. Each note's first line names its session, working directory and transcript.
- Under `~/.claude/projects/`, use `claude_project_glob` to locate matching projects. Check files in their `memory/` directories other than `MEMORY.md`. These are writes that got past the hook. Include them in the same approval step as inbox notes. Use `rm` only for approved removals, since the hook blocks Write and Edit there.
- Only if Sid asks, read his messages from the last 7 days of `.jsonl` transcripts in those matching projects for rules nobody saved. Use a subagent, and skip pasted logs over about 4 KB.

If this session was compacted (Claude only), recover Sid's messages from the transcript:

```sh
t=$(find ~/.claude/projects -maxdepth 2 -name "${CLAUDE_SESSION_ID}.jsonl" | head -1)
jq -r 'select(.type == "user" and (.message.content | type) == "string") | .message.content' "$t"
```

## 2. Keep only real lessons

Keep a candidate only if all of these hold:

- It stays true for months. No PR or deploy status, IDs, SHAs, PCRs, rosters, or details of this one task.
- An agent couldn't quickly learn it from the code, docs or `--help`.
- Something outside the agent backs it: Sid's words, a command's result, or a source you checked just now. Re-check factual claims before proposing them.
- Removing it would cause a mistake.

Closing remarks ("leave it", "looks good") and preferences for this one task aren't lessons.

Prefer fewer, stronger lessons. If a candidate only just passes these tests, skip it — and when you do propose several, say which is weakest.

## 3. Place each lesson

- Follow the shared index to the matching `<workstream>/README.md`, then its topic triggers. Read only the matching guides. A shared repo can contain several workstreams. If the owner is unclear, ask before placing the note.
- Keep near-universal rules in `AGENTS.md`. Put cross-project procedures in shared root guides. Put project lessons in that workstream's topics. Keep one canonical copy and link to it from any other relevant index.
- Search for overlap before proposing a change. If Sid corrected an existing rule, fix the wording or its trigger instead of adding a second copy.
- For a new topic, propose the topic and a one-line trigger in its nearest index together. For a new workstream, propose one root trigger and a small directory README. Follow the private guide repo's source map if present. Add a topic file only when it earns a separate read. Use the existing paths and link style. Never put private details in the skill repo.
- Match the file: short imperative bullets, nested bullets indented 2 spaces. For values that change, say where to look them up instead of copying them.

## 4. Propose, apply, commit

1. Show a numbered list. For each change: the full guide path relative to `memory/`, the action, the exact line as it would read (or the line to delete), and a one-line reason. Then list the inbox notes you would drop, each with a reason.
2. Stop and wait for Sid. Apply only what he approves, including his wording edits, with small Edit calls. Never rewrite a whole file.
3. Remove only the notes he decided on, whether accepted or dropped. Keep a mixed note until every part has been handled.
4. Trace each edited topic from the shared index. Run `python3 ~/Developer/frontierism/context/skills/audit-memory/stale-refs.py --plan <scope>` for the changed workstreams and check their guides and sources. Check that `AGENTS.md` is under about 120 lines, name any guide over about 200 lines as a split candidate, and make sure no credential-shaped strings went in.
5. Check status and review the diff in the guide repo. If a touched path includes someone else's edits, stop before staging it. Commit only the files you changed and push: `git add -- <files>`, `git commit -m "[agent-context] <what was learned>" -- <files>`, `git push`. Never bypass signing or hooks. If the push is rejected, stop and tell Sid.
6. Report what changed, what was dropped, and how many inbox notes remain.
