---
name: overall-project
description: Keeps one PROJECT-OVERVIEW.md per project - what it is, stack and commands, rules, active work and where each task stopped, progress, decisions - so a new session continues the work instead of starting from scratch. A SessionStart hook injects its summary into every new chat. Use for /overall-project, creating or updating a project overview, handing off between sessions, or "what is this project / where did we stop".
argument-hint: "init | save [note] | status | help"
---

# Overall project

- The file is `PROJECT-OVERVIEW.md` at the project root, in English. Everything above the `<!-- DETAILS` line is the summary (under 2000 characters) that the hook gives every new session; Architecture, Decisions, Open questions and Log below it are read on demand.
- `op.py` means `python $HOME/.claude/skills/overall-project/scripts/op.py`.
- The template is `assets/overview-template.md`; the save procedure is `references/save.md`.

## Commands

With no argument, run `status` and list the commands.

| Command | What to do |
|---|---|
| `init` | See below. |
| `save [note]` | Follow `references/save.md`. |
| `status` | Run `op.py status` and relay it briefly. If the hook is off, say to run `python <this skill>/scripts/install.py`. |
| `help` | List the commands, one line each. |

## init

1. If `PROJECT-OVERVIEW.md` already exists in this folder or a parent, say where and stop; offer `save` instead.
2. Scan cheaply, without reading source files one by one:
   - README and docs index;
   - manifest files (package.json, pyproject.toml, build.gradle, Cargo.toml, go.mod, ...) for stack and scripts;
   - the top-level tree, two levels deep;
   - CLAUDE.md or AGENTS.md;
   - `git log --oneline -20` and `git status --short`;
   - `.claude/graph-memory.md` if present.
3. Fill the template: project name, today's date, every summary section, and Architecture. Put exact run, build and test commands first in Stack and commands. Leave out what you could not confirm instead of guessing.
4. Show the user What it is and Active work and ask them to correct them, including what is in progress right now. Then write the file at the project root.
5. Tell the user to commit it, and, if `op.py status` shows `hook: off`, to run the installer.

## While working

The hook's instruction applies in every session: re-read before editing, edit only your own Active work line, save at the checkpoints in `references/save.md`, never write secrets.
