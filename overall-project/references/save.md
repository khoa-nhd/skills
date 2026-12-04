# Saving PROJECT-OVERVIEW.md

The file is `PROJECT-OVERVIEW.md` at the project root. Everything above the `<!-- DETAILS` line is the summary that every new session receives; the rest is read on demand.

## When to save

- after finishing a task or milestone;
- after the user confirms a decision;
- after a commit;
- before ending a reply where the work stops mid-task;
- when the user runs `/overall-project save [note]`.

Not after every edit.

## Procedure

1. **Re-read the file** right before editing. Another session may have changed it since this session started.
2. **Find your task's line** in Active work. If a `[slug]` matches what the user asked for in this session, it is yours. Otherwise add a line with a new short kebab-case slug. Edit only your own line; other lines belong to other sessions.
3. **Make targeted edits**, never a whole-file rewrite:
   - your Active work line: `- [slug] status — where it stopped (file/function) — next step — YYYY-MM-DD`;
   - when your task is finished: remove its Active work line and add a Log line `YYYY-MM-DD — what was finished` at the top of Log; keep the last ~20 Log lines;
   - Progress: update the milestone view if it changed;
   - Rules: add new conventions, gotchas or always/never items the user stated; merge duplicates; remove ones no longer true;
   - Decisions: `YYYY-MM-DD — decision — why`, newest first;
   - Open questions: add or remove;
   - What it is, Stack and commands, Architecture: only when they actually changed;
   - include the user's note if they passed one;
   - set `_Last updated: YYYY-MM-DD_`.
4. **If an edit fails because the file changed**, re-read it and redo your edit on the new content. Never overwrite other sessions' lines.
5. **Keep the summary under 2000 characters.** Check with `python $HOME/.claude/skills/overall-project/scripts/op.py status`. If it is over, shorten in this order:
   1. move architecture-like detail out of What it is and Stack and commands into Architecture;
   2. trim Progress to milestones;
   3. merge Rules;
   4. keep each Active work line to one line.
   Remove template placeholder comments once a section has real content.
6. **Report** what changed in one or two lines.

## What belongs in the file

Things a new session would otherwise rediscover at a cost or get wrong: what the project is for, exact commands, rules, where each piece of work stopped and what comes next, decisions and their reasons, traps someone hit.

Leave out what the code already says plainly (file lists, signatures), chat transcripts, and anything sensitive: keys, tokens, passwords, personal data. Keep names, UI strings and error messages exactly as they are.
