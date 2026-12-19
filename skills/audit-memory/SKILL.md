---
name: audit-memory
description: Audit Sid's agent-context guides against the current code. Re-verifies every factual line against freshly fetched repos, looks at what merged since the last audit for gaps a new task would trip on, restructures where that helps, edits the guides in place, and reports what changed plus the problems it found outside the guides. Commits only after Sid approves. Takes workstreams or guide paths to narrow the scope. Use only when Sid runs /audit-memory or explicitly asks for it.
argument-hint: "[workstream or guide ...] [since YYYY-MM-DD] [notes]"
disable-model-invocation: true
---

# Audit memory

Arguments: `$ARGUMENTS` (if that wasn't substituted, the text after the skill name in Sid's message).

Read `guide_repo`, source checkout paths and optional `survey_paths` from the private `~/.config/frontierism/work-context.json`. Under `agent-context/memory/`, `AGENTS.md` routes tasks to shared guides or a workstream's `README.md`. Each README routes to its own topics. The optional `agent-context/sources.json` maps workstreams to source repo names and history filters.

Keep the guides short enough to use at the start of a task. A guide that explains how everything works goes stale and boxes agents in, and they stop thinking from first principles. A line earns its place only if:

- it stays true for months (for IDs, SHAs, PCRs, versions and counts that change, it says where to look them up);
- an agent couldn't quickly learn it from the code, docs or `--help`;
- removing it would cause a mistake: it's a trap, an invariant, one of Sid's rules, or a pointer that saves real search time.

Prefer where something lives and why it matters over how it works.

## 1. Scope and ground rules

- Resolve workstreams, `workstream/topic` paths or unique guide names, with or without `.md`. No selectors means all guides recursively, including indexes. Pass only selectors to `python3 ~/Developer/frontierism/context/skills/audit-memory/stale-refs.py --plan [selectors ...]`. Use its canonical paths and sources throughout. Resolve ambiguous names with Sid. `since YYYY-MM-DD` overrides the baseline. Remaining arguments are guidance.
- Always read the shared index and follow its safety and evidence rules. Read the selected workstream indexes for context. When auditing a single topic, check its route without expanding the audit to sibling guides. In a shared repo, use the service and changed paths to choose the route. Do not infer it from the launch directory.
- Unless Sid supplied a baseline, use each guide's own `last audited:` date (the first date in its comment), and the survey in step 3 starts from the oldest one in scope.
- Only files in `agent-context/` change, besides your own scratch files and worktrees. Everything else is read-only: no pushes, GitHub writes, or cluster, cloud, chain or Vercel changes. A read-only live check is fine when a line describes live state; print the kube context first.
- Run `git status --short -- agent-context/` in the guide repo before you start. If a file you'll edit already has uncommitted changes, ask Sid before touching it.
- Don't print files that can hold secrets (`.env*`, `validator.toml`, stack configs); grep for the key you need.

## 2. Get fresh sources

- `git fetch origin` once per source in the plan and in any other repo the selected guides cite. Then read at `origin/<default branch>`, never at the working tree of someone's checkout, and note each head's SHA for the report. If a fetch fails, say so; don't audit against a stale ref silently.
- `git show <ref>:<path>`, `git grep <pattern> <ref>` and `git ls-tree -r <ref>` read at the head without a checkout. Add a detached worktree at the head, under that repo's `.claude/worktrees/`, only to run something or to give subagents plain file reads, and remove it when you're done.
- If a git command is refused outside your checkout, or your sandbox blocks the network or writes outside your workspace, ask Sid to allow it or to rerun from a session started in the guide repo.

## 3. Survey what changed

- Use `git log --since='<baseline> 00:00' --format='%h %ad %s' --date=short <ref>` in the guide repo and the sources for each selected workstream. For a source, append `--` and its plan pathspecs when nonempty. For the guide repo use its own `survey_paths`. Keep different filters for the same shared repo separate. Group changes by area and identify crates, modules, workflows, docs, CLI commands or scripts that were added, moved or removed.
- Run the same scanner with the same selectors without `--plan`. It checks backticked references against each group's default branches and the guide checkout. It flags missing, stale-only and downstream-only hits. A match by basename is a lead. Verify the exact owner and path. For a change found only on a PR head, cite the head separately. Do not describe it as merged or deployed.
- Notes in `agent-context/inbox/` are leads too. Leave them for `/learn`.

## 4. Audit

Run two passes, accuracy and coverage, then look at the structure. Spend effort where drift is likely: lines about areas with commits since the baseline, or hit in step 3, get a full check. The rest still get checked, just faster.

- **Accuracy.** If your tool has subagents, give each guide to one with fresh context rather than a fork of yours. Split guides over about 120 lines at `##` boundaries, and if your tool runs only a few subagents at once, pair up small guides. Brief each from `~/Developer/frontierism/context/skills/audit-memory/auditor-brief.md`: fill in every field, and pass on the commits and leads for its area, Sid's notes, and your own questions. Without subagents, work through the brief yourself, one guide at a time.
- **Coverage.** Pick 3–5 relevant PRs merged since the baseline, covering the selected workstreams and a shared repository when applicable, favoring ones with long review threads or follow-up fixes. For each, write down from its title and linked issue alone where the guides would send you and what they'd warn about. Then read the PR, its review threads and any follow-up fix, and compare. A durable trap the guides missed is a candidate line. The brief's coverage section runs this in a subagent.
- **Structure.** Trace a real task from `AGENTS.md` through each selected index to the relevant code or runbook. Test a shared-repo task with two different services. Check that unrelated guides stay out of both paths. Look for areas without a useful entry point and propose splits for guides over about 200 lines.

## 5. Decide and edit

- Reports are leads. Check a finding yourself at the recorded heads before acting on it. Prefer the real artifact (a built binary's `--help`, the rendered config, a read-only live query) to a reading of the code, but build at most once, in your own session, and only when the code can't settle a claim that matters.
- Sid's rules (never, always, ask me) stay, even when a report questions one. Update a name a rule refers to if it changed, and report rules that conflict with each other or with a script.
- For each line: keep it, update it, delete it (no longer true, or not worth its tokens), merge a duplicate into the most canonical guide, or move it to a better one. Point to another repo's `CLAUDE.md`, `AGENTS.md` or runbook instead of restating it.
- Add only what clears the bar above. When a guide nears its size limit, cut something weaker instead of growing it.
- Write only what you verified: no speculation, estimates or hedges. Leave a line you couldn't verify as it was, and list it in the report.
- Edit in place with small, targeted edits; never rewrite a whole file. Match the file: short imperative bullets, nested bullets indented 2 spaces, and Sid's voice for his rules.
- Give a new topic a one-line trigger in the workstream README using the existing path style. Reserve the shared index for common rules, shared guides and one trigger per workstream. Keep repo names and filters in the private source map. Include any required routing edits in the scope and report.
- Set `last audited:` to today in each guide you audited in full. After a partial audit, keep the date and add what you re-checked, e.g. `2026-09-12 (repos re-checked 2026-09-28)`.
- Don't fix anything outside `agent-context/`, such as code bugs, stale design docs or code comments, config drift or broken scripts. Collect them for the report.

## 6. Check

- Re-run the plan and scanner on the affected paths. Resolve any new finding or report its evidence and scope explicitly.
- Keep `AGENTS.md` under about 120 lines, and name any guide over about 200 as a split candidate.
- Verify that each topic is reachable through its nearest index, every workstream is reachable from `AGENTS.md`, and headings cited by skills still exist. Check aliases without auditing the same file twice. A scoped audit must leave unrelated guides and their dates intact.
- No credential-shaped strings, secrets or volatile values went in.
- Read the whole diff (`git diff -- agent-context/`) end to end, as a reviewer would.

## 7. Report and wait

- One line on scope: which guides, checked against which heads (repo and short SHA), and the net line change.
- The wrong or stale claims you fixed, most consequential first.
- What's new: guides, sections, and invariants that could do real damage if missed.
- Deletions Sid should double-check.
- Problems outside the guides, each with its evidence and the likely fix. Call a code bug suspected unless you reproduced it the way CI runs, and for live state, name the layer your evidence proves.
- Loose ends: split candidates, lines you couldn't verify, partial audits, and inbox notes the audit already covered, so `/learn` can drop them.

Then stop and ask whether to commit. On Sid's go, re-run `git status --short -- agent-context/` in the guide repo, and if a file you changed also holds edits you didn't make, ask first. Then commit and push: `git add -- <files>`, `git commit -m "[agent-context] <what the audit changed>" -- <files>`, `git push`. Commit only your files, and never bypass signing or hooks. If the push is rejected, stop and tell Sid.
