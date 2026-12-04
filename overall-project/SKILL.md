---
name: overall-project
description: Keeps one detailed PROJECT-OVERVIEW.md per project - what it is, features, stack and commands, layout, how it works, rules, active work and where each task stopped, progress, plus in-depth architecture, data model, flows, module map, testing, release, known issues and decisions - so a new session continues the work instead of starting from scratch. A SessionStart hook injects its summary into every new chat. Use for /overall-project, creating, refreshing or updating a project overview, handing off between sessions, or "what is this project / where did we stop".
argument-hint: "init | refresh | save [note] | status | help"
---

# Overall project

- The file is `PROJECT-OVERVIEW.md` at the project root, in English.
- Everything above the `<!-- DETAILS` line is the summary (under 6000 characters). The hook gives it to every new session.
- The details below that line have no length limit and are read on demand: features in depth, architecture, data model, key flows, module map, setup, testing, release, known issues, glossary, decisions, open questions, log.
- `op.py` means `python $HOME/.claude/skills/overall-project/scripts/op.py`.
- The template is `assets/overview-template.md`.

## Commands

With no argument, run `status` and list the commands.

| Command | What to do |
|---|---|
| `init` | Follow `references/build.md` to write the file for the first time. |
| `refresh` | Follow `references/build.md` to rebuild the descriptive sections of an existing file from the code, keeping Active work, Decisions, Open questions, Log and Rules. Use it when the file is thin or out of date. |
| `save [note]` | Follow `references/save.md`. |
| `status` | Run `op.py status` and relay it briefly. If the hook is off, say to run `python <this skill>/scripts/install.py`. |
| `help` | List the commands, one line each. |

## While working

The hook's instruction applies in every session:
- read the detail sections your task touches before exploring the code;
- re-read the file before editing, and edit only your own Active work line;
- save at the checkpoints in `references/save.md`, keeping the detail sections true when the code changes;
- never write secrets.
