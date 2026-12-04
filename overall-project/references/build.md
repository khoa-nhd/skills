# Building the overview: init and refresh

`init` writes `PROJECT-OVERVIEW.md` for the first time. `refresh` rebuilds the descriptive sections of an existing one from the code. Both follow the steps below; the differences are marked.

The goal: a new session that reads only the summary knows what the project is, what it can do, how it is laid out, how it works, how to run and test it, and where the work stands. A session that also reads a details section knows that area well enough to start changing code without exploring first. Write it so that holds.

## 1. Start

- **init:** if `PROJECT-OVERVIEW.md` already exists in this folder or a parent, say where and offer `refresh` instead. Stop.
- **refresh:** read the whole existing file. Keep its Active work, Decisions, Open questions and Log exactly, and keep its Rules (merge in new ones). Everything else is rebuilt.

## 2. Read the project

Read the code, not just the README. Cover:

- README, docs index, CLAUDE.md or AGENTS.md, CONTRIBUTING, changelog;
- manifests (package.json, pyproject.toml, build.gradle, Cargo.toml, go.mod, manifest.json, ...): stack, versions, scripts;
- the tree, two to three levels deep, skipping dependencies and build output;
- entry points and the main modules they reach: read them, following imports one or two levels;
- types, schemas, models, migrations, storage code;
- config and environment handling (names of env vars, never their values);
- tests: layout, helpers, what they cover;
- build, release and CI files;
- `docs/` specs and plans, and `.claude/graph-memory.md` if present;
- `git log --oneline -30` and `git status --short`.

**Use a subagent when the project has more than about 30 source files.** Dispatch one with `model: sonnet` (Explore or general-purpose). Give it the template path (`assets/overview-template.md` in this skill), this file's path, and the project root. Ask it to read as above and write a full draft to a file in your scratchpad, then return only the draft's path and a few lines on what it could not determine. Then read the draft yourself and check it (step 4). For a small project, read it yourself.

## 3. Write

Fill every section of the template. For a section that does not apply, write one line saying so (for example "No database: all state is in chrome.storage.local") rather than leaving it empty or deleting it.

**Summary (above the DETAILS marker), 3,000–6,000 characters:**

| Section | Must contain |
|---|---|
| What it is | purpose, the problem it solves, users, how it is installed or deployed, platform, current version and state |
| Main features | one line per user-visible feature |
| Stack and commands | exact commands first (install, dev, build, test, lint, package), then stack and entry points |
| Project layout | one line per top-level folder or key file |
| How it works | 4–8 lines: core mechanism, data flow, who owns state |
| Rules | conventions and always/never items; include the important ones from CLAUDE.md, not just a pointer to it |
| Active work | `- [slug] status — where it stopped — next step — date` |
| Progress | done milestones, what is next, what is out of scope |

**Details (below the marker), no length limit:** fill each section with specifics. Name files, functions, types, settings and commands. A mid-size project usually ends up with 10,000–30,000 characters here. Prefer concrete facts over descriptions: "`Engine.enqueue()` in `src/extension/engine.ts` serialises every state change" beats "the engine manages state".

Write in English and keep sentences short, but completeness wins over brevity. Do not paste code. Never write secrets.

## 4. Check

- Every file path you named exists. Check them with one batched `ls` or `test -e`.
- Every command you wrote exists in the manifest scripts or the docs.
- Nothing is guessed. Mark anything you could not confirm as `(unconfirmed)`, or leave it out.
- The summary is 6000 characters or less (`op.py status`).

## 5. Confirm and write

- **init:** show the user What it is, Main features and Active work, and ask them to correct them, especially what is in progress right now. Then write the file at the project root.
- **refresh:** tell the user in a few lines what changed (sections added or rewritten, size before and after), then write the file.

Then tell the user to commit it. If `op.py status` shows `hook: off`, tell them to run the installer.
