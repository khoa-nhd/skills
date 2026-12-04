# overall-project

One plain overview file per project, so every new Claude Code session knows what the project is, what exists, what is being worked on and where each piece of work stopped. It continues the work instead of starting from scratch.

## How it works

- **`PROJECT-OVERVIEW.md`** at the project root, in English. A `<!-- DETAILS` marker line splits it:
  - **Summary** (under 6000 characters, about 1,500 tokens), shown to every new session: What it is, Main features, Stack and commands, Project layout, How it works, Rules, Active work (one `[slug]` line per task), Progress.
  - **Details**, no length limit, read when a task needs them: Features in depth, Architecture, Data model and storage, Key flows, Module map, Setup and environment, Testing, Release and deploy, Known issues and tech debt, Glossary, Decisions, Open questions, Log.
- **A global SessionStart hook** (on startup, `/clear` and compact). In a folder with the file, or below one, it injects the summary, a freshness line, and a short instruction to keep the file current. The freshness line shows days since the last update and commits since the file was last committed, and warns when the file may be stale. In other folders it prints nothing.
- **Parallel sessions** each edit only their own Active work line, re-reading the file before every edit.

No graph, no index, no dependencies: Python 3.10+ standard library only.

## Install (once per machine)

```bash
python D:/DangKhoa/project/skills/overall-project/scripts/install.py
```

This links `~/.claude/skills/overall-project` to this folder and registers the SessionStart hook in `~/.claude/settings.json`. The first run backs up the old file as `settings.json.overall-project.bak`. Other hooks, including graph-memory's, are kept.

```bash
python D:/DangKhoa/project/skills/overall-project/scripts/install.py --status
python D:/DangKhoa/project/skills/overall-project/scripts/install.py --uninstall
```

`--uninstall` removes the link and the hook. Project files are not touched.

## Use it in a project

| Command | What it does |
|---|---|
| `/overall-project init` | Reads the project's code and docs (through a Sonnet subagent for projects over ~30 source files), writes every section, checks that named files and commands exist, asks you to correct what it is and what is in progress, then writes the file |
| `/overall-project refresh` | Rebuilds the descriptive sections of an existing file from the code, keeping Active work, Decisions, Open questions, Log and Rules. Use it when the file is thin or out of date |
| `/overall-project save [note]` | Updates the file from this session: own Active work line, Progress, the sections the work changed, Rules, Decisions, Log, date |
| `/overall-project status` | Shows the file, summary size against the cap, freshness, and whether the hook is on |

Claude also saves on its own: after finishing a task, after you confirm a decision, after a commit, and before stopping mid-task.

Commit `PROJECT-OVERVIEW.md` so other machines and teammates get it.

## With graph-memory

The two are independent. graph-memory keeps a code graph and short, capped notes in `.claude/graph-memory.md`. overall-project keeps a richer overview that is readable by people too. Both hooks can run in the same project.

## Tests

```bash
python -m unittest discover -s overall-project/tests -v
```
