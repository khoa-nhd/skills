# overall-project — design

Date: 2026-12-04
Status: draft, awaiting approval

## Intent

The user works on one project across many Claude Code sessions. Each new session starts knowing nothing, so it re-reads the codebase, asks questions that were already answered, or redoes or contradicts earlier work. The goal: **a new session understands the project and continues from where the work stands, instead of starting from scratch.**

`overall-project` keeps one plain-text overview file per project, written in English, and a global SessionStart hook puts its essential part into every new session automatically.

## Goals

- One file per project, `PROJECT-OVERVIEW.md` at the project root, that says what the project is, what exists, what is being worked on, and how far each piece of work has got.
- Every new session (startup, `/clear`, compact) receives the file's summary part automatically, with no command typed. This is deterministic: a script injects it, Claude does not choose to.
- The summary alone is enough to start working: what it is, stack, run/test commands, rules, active work with where it stopped and the next step.
- Details that are only sometimes needed (decisions and their reasons, architecture, log) live below the summary and are read on demand. The file can grow; per-session token cost stays small.
- Several sessions can work on the same project at the same time without overwriting each other's progress.
- Claude keeps the file current on its own at checkpoints, not only when the user types a command.

## Non-goals

- No graph, no graphify, no code indexing. Plain file only.
- Not a replacement for `graph-memory`; the two are independent and can coexist in one project.
- Not a chat transcript or a changelog of every edit.
- No syncing across machines beyond what git already does with the file.

## Anti-goals (failure even if it works)

- The hook injects so much that every session, even a one-line question, pays a large token cost.
- The summary is too thin to act on, so new sessions still re-explore the project.
- Two parallel sessions clobber each other's entries.
- The file goes stale and confidently misleads a new session.
- Secrets (keys, tokens, passwords, personal data) end up in the file.

## Approaches

| | How | Trade-off |
|---|---|---|
| **A. Global hook injects the summary (chosen)** | One SessionStart hook for the whole machine, installed once like graph-memory's. In a folder with `PROJECT-OVERVIEW.md` it injects the summary part (~2,000 chars) and tells Claude where the details are. Elsewhere it prints nothing. | Small fixed cost per session; file can be any length. Needs a one-time `install.py` and a Python script. Details are read only when Claude decides they are needed. |
| B. `@PROJECT-OVERVIEW.md` import in CLAUDE.md | `init` adds the import line; Claude Code loads the whole file every session. | No install, no script, guaranteed full read. But every session pays for the whole file, so the file must be kept short, which defeats the point. |
| C. Hook injects the whole file | — | Costs as much as B and needs the install of A. Dropped. |

The user picked **A** because saving tokens matters more to them than a guaranteed full read. To make A safe, everything a new session needs immediately goes in the summary part, which is always injected.

## Design

### Skill layout (in this repo)

```
overall-project/
  SKILL.md            commands and procedures, short
  README.md           what it is, install, usage
  assets/overview-template.md
  references/save.md  section rules and the save procedure
  scripts/op.py       session-start (hook), status, find-root
  scripts/install.py  junction/symlink + hook registration, --status, --uninstall
  tests/              unittest for op.py and install.py
```

Python standard library only (Python 3.10+), same as graph-memory. Add a row to the repo `README.md`.

### Install

`python overall-project/scripts/install.py`, mirroring graph-memory's installer:
- links `~/.claude/skills/overall-project` to the repo folder (junction on Windows, symlink elsewhere);
- adds a SessionStart hook with matcher `startup|clear|compact` running `op.py session-start` to `~/.claude/settings.json`, backing the file up first and leaving other hooks (including graph-memory's) untouched;
- `--status` and `--uninstall` as in graph-memory. Uninstall never touches project files.

### The file: `PROJECT-OVERVIEW.md`

At the project root, English, Markdown. A marker line splits it:

```markdown
# Project overview: <name>
<!-- overall-project. Everything above the DETAILS marker is shown to every new session. -->
_Last updated: 2026-12-04_

## What it is
One short paragraph: purpose, users, current state (prototype / in use / ...).

## Stack and commands
Language, frameworks, entry points. Exact run, build and test commands first.

## Rules
Conventions, gotchas, and any always/never the user stated. One line each.

## Active work
- [auth-refactor] in progress — stopped in `src/auth/session.ts` refreshToken() — next: add expiry test — 2026-12-04
- [landing-page] blocked — waiting on copy from user — 2026-12-02

## Progress
Done: ... / Next up: ... (milestone level, a few lines)

<!-- DETAILS: below this line is read on demand -->

## Architecture
Main parts and how they connect, where things live.

## Decisions
- 2026-12-04 — decision — why. Newest first.

## Open questions

## Log
- 2026-12-04 — what was finished. Newest first, keep the last ~20.
```

- **Summary** = everything above the `DETAILS` marker. Target under ~2,000 characters; the save procedure keeps it there by moving detail below the marker.
- **Active work** has one line per task, keyed by a short slug in brackets. A session only edits its own task's line. This is what makes parallel sessions safe.
- **Progress** is milestone-level; finished tasks leave Active work and get a Log line.

### Hook: `op.py session-start`

- Reads the hook JSON on stdin for `cwd`; finds the project root by walking up from `cwd` to the first folder containing `PROJECT-OVERVIEW.md`, stopping at the home folder (a file in home itself is ignored).
- No file found → print nothing, exit 0, fast. Any error → print nothing, exit 0 (never break session start).
- File found → emit `hookSpecificOutput.additionalContext` containing:
  1. one header line: path to the file, last-updated date, and, in a git repo, how many commits were made since the file was last changed (staleness signal);
  2. the summary part, capped at ~2,000 characters; if cut, a line saying so;
  3. a short standing instruction: details (architecture, decisions, log) are below the DETAILS marker in the file, read them when the task touches them; keep the file current per `/overall-project save` after finishing a piece of work, making a decision, or stopping mid-task; edit only your own Active work line; never write secrets.
- `op.py session-start --plain` prints the same as plain text, for manual checks.

### Commands (`/overall-project <cmd>`)

| Command | Does |
|---|---|
| `init` | If the file exists, say so and stop. Otherwise scan cheaply (README, manifest files such as package.json / pyproject / build.gradle, top-level tree, CLAUDE.md, recent `git log`, graph-memory notes if present), draft the file from the template, then ask the user to correct "What it is" and "Active work" before saving. |
| `save [note]` | Follow `references/save.md`: re-read the file first, update only what this session changed (own Active work line, Progress, new Rules/Decisions, a Log line), move finished tasks to Log, keep the summary under the cap, update the date, report in 1–2 lines. Uses targeted edits, not a whole-file rewrite, so parallel sessions' lines survive. |
| `status` | Run `op.py status`: file path, size of summary vs cap, last updated, commits since, whether the hook is installed. |
| (none) / `help` | Status plus the command list. |

Auto-save: the injected instruction (above) makes Claude save at checkpoints even when the skill is not loaded; the skill's `save` procedure is the reference for how.

## Constraints

- Windows 11 with Git Bash and PowerShell is the main environment; paths and the junction must work there. Also work on macOS/Linux.
- Hook must be fast (well under a second) and silent in folders without the file.
- Coexist with graph-memory's hooks in the same `settings.json`.
- English file content; skill docs in English like the rest of the repo.

## Calls made after the builder check (designer's calls, not user decisions)

1. **Auto-save without the skill loaded.** The injected instruction carries the short save rule itself (re-read, edit own line, update Progress/Decisions/Log, date, no secrets) in a few lines, plus the absolute path to `~/.claude/skills/overall-project/references/save.md` for the full procedure. **Checkpoints are concrete:** after finishing a task or milestone, after the user confirms a decision, after a commit, and before ending a reply where work stops mid-task. Not after every edit.
2. **Task slugs.** Claude infers the task from the user's request: if an Active work line matches, that slug is its own; otherwise it adds a new line with a short kebab-case slug. No per-session registry. **Concurrency:** always re-read right before editing and use targeted edits; if an edit fails because the file changed, re-read and retry. No locking or merge helper.
3. **Summary cap.** Not enforced by failing. `op.py status` reports summary size against the cap. When over, `save` shortens in this order: move architecture-like detail out of "What it is" and "Stack" to Architecture, trim Progress to milestones, merge Rules, keep Active work lines to one line each. The hook truncates anything still over the cap and says so.
4. **Staleness.** If the file is 10+ commits behind or 7+ days old with commits since, the header adds: "may be stale — verify against the code before relying on Active work and Progress". Raw numbers are shown either way.
5. **Git.** The file is meant to be committed (other machines and teammates get it, and the commit-count signal works). `init` does not touch `.gitignore`. If the file is untracked or the folder is not a git repo, staleness falls back to file mtime (days only). The no-secrets rule is stated in the template comment and the injected instruction.
6. **Hook output** is identical for `startup`, `clear` and `compact`.

## Revision 2026-12-04: richer overview

The first real file (Orchestab) came out thin: about 4,300 characters in all, with the summary saying little. The user asked for an overview detailed enough for Claude to understand the project in depth, and a summary that carries real information.

Changes:
- **Summary cap raised from 2,000 to 6,000 characters** (about 1,500 tokens per session). Claude Code keeps hook context under 10,000 characters, so the header and instruction still fit.
- **Summary sections:** What it is, Main features, Stack and commands, Project layout, How it works, Rules, Active work, Progress.
- **Details have no length limit:** Features in depth, Architecture, Data model and storage, Key flows, Module map, Setup and environment, Testing, Release and deploy, Known issues and tech debt, Glossary, Decisions, Open questions, Log. They cost nothing per session because they are read on demand.
- **`init` reads the code**, not just the README (`references/build.md`). It uses a Sonnet subagent for projects over about 30 source files, then checks that every path and command it names exists.
- **New `refresh` command** rebuilds the descriptive sections of an existing file. It keeps Active work, Decisions, Open questions, Log and Rules.
- **`save` keeps detail sections true** when the work changes features, flows, types, modules, commands or release steps.

## Left to the builder

- Exact cap value (around 2,000 chars) and truncation wording.
- Exact wording of the injected instruction and of SKILL.md, kept short.
- How much code to share with graph-memory's installer (copy and adapt is fine; no cross-skill import).
- Test cases: file present/absent, walk-up and home stop, truncation, marker missing (treat whole file as summary, capped), malformed stdin, install/uninstall on a temp settings file.
