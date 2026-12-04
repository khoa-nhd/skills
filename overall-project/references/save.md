# Saving PROJECT-OVERVIEW.md

The file is `PROJECT-OVERVIEW.md` at the project root. Everything above the `<!-- DETAILS` line is the summary that every new session receives (under 6000 characters). The details below it have no length limit and are read on demand.

## When to save

- after finishing a task or milestone;
- after the user confirms a decision;
- after a commit;
- before ending a reply where the work stops mid-task;
- when the user runs `/overall-project save [note]`.

Not after every edit. If the file is thin or far behind the code, use `/overall-project refresh` (see `build.md`) instead of patching it.

## Procedure

1. **Re-read the file** right before editing. Another session may have changed it since this session started.
2. **Find your task's line** in Active work. If a `[slug]` matches what the user asked for in this session, it is yours. Otherwise add a line with a new short kebab-case slug. Edit only your own line; other lines belong to other sessions.
3. **Make targeted edits**, never a whole-file rewrite:
   - **Your Active work line:** `- [slug] status — where it stopped (file/function) — next step — YYYY-MM-DD`.
   - **When your task is finished:** remove its Active work line and add a Log line `YYYY-MM-DD — what was finished` at the top of Log. Keep the last ~30 Log lines.
   - **Progress:** update the milestone view.
   - **The sections this session's work changed.** If you added or changed a feature, flow, type, module, command, setting or release step, update Main features, Project layout or How it works in the summary, and Features in depth, Data model and storage, Key flows, Module map, Setup and environment, Testing or Release and deploy in the details. Name files and functions. A stale detail section misleads the next session more than a missing one.
   - **Known issues and tech debt:** add bugs or limits you found; remove ones you fixed.
   - **Rules:** add new conventions, gotchas or always/never items the user stated. Merge duplicates and remove ones that are no longer true.
   - **Decisions:** `YYYY-MM-DD — decision — why`, newest first.
   - **Open questions:** add or remove.
   - **The user's note**, if they passed one.
   - **The date:** set `_Last updated: YYYY-MM-DD_`.
4. **If an edit fails because the file changed**, re-read it and redo your edit on the new content. Never overwrite other sessions' lines.
5. **Keep the summary under 6000 characters.** Check with `python $HOME/.claude/skills/overall-project/scripts/op.py status`. If it is over, move detail out of the summary into the matching detail section: per-feature detail to Features in depth, mechanism detail to Architecture or Key flows, file-level detail to Module map. Then trim Progress to milestones and keep each Active work line to one line. Never shorten the details to save space.
6. **Report** what changed in one or two lines.

## What belongs in the file

- **Summary:** enough for a new session to know what the project is, what it does, how it is laid out, how it works, how to run and test it, the rules, and where the work stands.
- **Details:** enough to start changing an area without exploring it first. Use specific file, function and type names, data shapes, flows step by step, decisions with their reasons, and traps someone hit.

Leave out chat transcripts, pasted code, and anything sensitive: keys, tokens, passwords, personal data. Keep names, UI strings and error messages exactly as they are.
