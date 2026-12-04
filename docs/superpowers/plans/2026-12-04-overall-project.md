# overall-project Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Claude Code skill that keeps one `PROJECT-OVERVIEW.md` per project and a global SessionStart hook that injects its summary part into every new session, so a new session continues the work instead of starting from scratch.

**Architecture:** `overall-project/scripts/op.py` (stdlib Python) finds the file, splits it at the DETAILS marker, caps the summary, adds a staleness header and a standing save instruction, and prints SessionStart JSON. `install.py` links the skill into `~/.claude/skills` and registers the hook, adapted from graph-memory's installer. `SKILL.md` + `references/save.md` + `assets/overview-template.md` tell Claude how to init and save.

**Tech Stack:** Python 3.10+ standard library, `unittest`, git CLI (optional at runtime).

**Spec:** `docs/superpowers/specs/2026-12-04-overall-project-design.md`

## Global Constraints

- Python standard library only, Python 3.10+.
- File name `PROJECT-OVERVIEW.md` at the project root; content in English.
- Summary = everything above the first line starting with `<!-- DETAILS`; summary cap `2000` characters.
- Hook matcher `startup|clear|compact`; output identical for all three.
- Hook never fails a session: on any error or no file, print nothing and exit 0. Must run well under 1 second when there is no file.
- Stale warning when commits since the file's last commit ≥ 10, or file is ≥ 7 days old and commits since > 0. Untracked file or no git: show days only, no warning.
- Must work on Windows 11 (junction, paths with spaces) and macOS/Linux.
- Never touch graph-memory's hooks or files; never touch `.gitignore`.
- Skill docs in English.

## Review Focus

- File without a DETAILS marker → whole file treated as summary, capped (test in Task 1).
- File saved with a UTF-8 BOM or invalid bytes (Windows editors) → read with `utf-8-sig`, `errors="replace"`, no crash, no BOM in output (Task 1).
- Empty, garbage, or `cwd`-less stdin → fall back to `os.getcwd()`, never error (Task 1).
- Single summary line longer than the cap → hard cut at the cap with the truncation note (Task 1).
- Git repo with no commits, or file untracked → `commits=None`, no warning, no crash (Task 2).

## Model per task (per CLAUDE.md)

| Task | Model | Why |
|---|---|---|
| 1 op.py hook core | sonnet | code + tests |
| 2 staleness + status | sonnet | git edge cases |
| 3 install.py | sonnet | settings.json safety, Windows paths |
| 4 skill docs + template | sonnet | writing that must match op.py's instruction |
| Final branch review | opus | whole-branch review |

---

### Task 1: op.py — find, split, cap, session-start output

**Files:**
- Create: `overall-project/scripts/op.py`
- Test: `overall-project/tests/test_op.py`

**Interfaces:**
- Produces (module constants): `FILENAME = "PROJECT-OVERVIEW.md"`, `MARKER = "<!-- DETAILS"`, `SUMMARY_CAP = 2000`, `SKILL_DIR = Path(__file__).resolve().parent.parent`.
- Produces: `find_root(start: Path, home: Path | None = None) -> Path | None` — walk up from `start` to the first folder holding `FILENAME`; stop before `home` (default `Path.home()`); a file in `home` itself is ignored.
- Produces: `read_overview(path: Path) -> str` — `utf-8-sig`, `errors="replace"`.
- Produces: `split_summary(text: str) -> tuple[str, bool]` — text above the first line whose stripped form starts with `MARKER`, and whether a marker was found.
- Produces: `cap_summary(summary: str, cap: int = SUMMARY_CAP) -> tuple[str, bool]` — cut at the last newline at or before `cap`; if no newline fits, hard cut at `cap`. Returns (text, was_cut).
- Produces: `build_context(root: Path, header: str = "") -> str` — Task 2 passes the staleness header; until then default empty.
- Produces: `main(argv: list[str] | None = None) -> int` with subcommands `session-start [--plain]` (and `status` added in Task 2).

- [ ] **Step 1: Write failing tests** in `test_op.py` (import `op` via `sys.path.insert` of `../scripts`), using `tempfile.TemporaryDirectory`:
  - `test_find_root_walks_up`: file at `tmp/proj/PROJECT-OVERVIEW.md`, start at `tmp/proj/a/b`, `home=tmp` → `tmp/proj`.
  - `test_find_root_ignores_home`: file at `tmp/PROJECT-OVERVIEW.md`, start `tmp/x`, `home=tmp` → `None`.
  - `test_split_with_marker`: `"A\n<!-- DETAILS: below -->\nB"` → `("A\n", True)`.
  - `test_split_without_marker`: `"A\nB"` → `("A\nB", False)`.
  - `test_cap_cuts_at_line`: 30 lines of 100 chars, cap 2000 → result ≤ 2000, ends with `"\n"`, `was_cut` True.
  - `test_cap_long_single_line`: one 5000-char line → length 2000, `was_cut` True.
  - `test_read_bom`: file bytes `b"\xef\xbb\xbf# T\n\xff"` → text starts with `"# T"`, no exception.
  - `test_session_start_silent_without_file`: run `op.py session-start` as subprocess with stdin `{"cwd": <empty tmp>}` → exit 0, stdout `""`.
  - `test_session_start_silent_on_garbage_stdin`: stdin `"not json"`, subprocess `cwd=<empty tmp>` → exit 0, stdout `""`.
  - `test_session_start_json`: file with summary `"# Project overview: X\n## Active work\n- [a] doing\n"` + marker + `"## Log\nSECRET-DETAIL\n"` → stdout parses as JSON; `hookSpecificOutput.hookEventName == "SessionStart"`; `additionalContext` contains `"[a] doing"` and `"PROJECT-OVERVIEW.md"`, does not contain `"SECRET-DETAIL"`.
  - `test_session_start_truncation_note`: 4000-char summary → context contains `"summary truncated"`.
  - `test_session_start_plain`: `--plain` → stdout is not JSON and contains `"[a] doing"`.

- [ ] **Step 2: Run, expect failures**
  Run: `python -m unittest discover -s overall-project/tests -v`
  Expected: errors importing `op` / attributes missing.

- [ ] **Step 3: Implement op.py.** Read stdin with a 2 s thread timeout (as graph-memory's `read_stdin` in `graph-memory/scripts/gm.py` does); take `cwd` from the JSON if it is a dict with a string `cwd`, else `os.getcwd()`. Wrap the whole `session-start` body in `try/except Exception: return 0`. Force `sys.stdout.reconfigure(encoding="utf-8")`. `build_context` returns, in order: a first line `Project overview: <posix path to file>` plus `header`; a blank line; the capped summary; if cut, `[summary truncated at 2000 chars — open the file for the rest]`; then this standing instruction (exact copy, `{save_md}` = posix path of `SKILL_DIR / "references" / "save.md"`):

  ```
  Details (Architecture, Decisions, Open questions, Log) are below the DETAILS marker in that file; read them when your task touches them.
  Keep the file current: after finishing a task or milestone, after the user confirms a decision, after a commit, and before ending a reply where work stops mid-task. Re-read the file right before editing; edit only your own Active work line (match an existing [slug] or add one); update Progress, Decisions, Log and the Last updated date with targeted edits; if an edit fails because the file changed, re-read and retry. Never write secrets. Full procedure: {save_md}
  ```

- [ ] **Step 4: Run tests, expect PASS**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 5: Commit**
  `git add overall-project/scripts/op.py overall-project/tests/test_op.py && git commit -m "Add overall-project hook core"`

---

### Task 2: Staleness header and `status`

**Files:**
- Modify: `overall-project/scripts/op.py`
- Test: `overall-project/tests/test_staleness.py`

**Interfaces:**
- Consumes: `find_root`, `read_overview`, `split_summary`, `build_context(root, header)`, `SUMMARY_CAP` from Task 1.
- Produces: `@dataclass Staleness: days: int; commits: int | None; stale: bool`.
- Produces: `staleness(root: Path, file: Path, now: float | None = None) -> Staleness` — `days` from file mtime; `commits` = `git rev-list --count <H>..HEAD` where `H = git log -1 --format=%H -- <file>`, `None` if git is missing, the folder is not a repo, the repo has no commits, or `H` is empty; each git call `timeout=3`. `stale = commits is not None and (commits >= 10 or (days >= 7 and commits > 0))`.
- Produces: `header_for(s: Staleness) -> str` — e.g. ` — updated 3 days ago, 4 commits since`; commits part omitted when `None`; when `stale`, append ` — may be stale: verify against the code before relying on Active work and Progress`.
- Produces: `op.py status` — prints file path (or `no PROJECT-OVERVIEW.md found from <cwd>`), `summary: <n>/2000 chars` (+ ` OVER CAP` when over), marker present yes/no, the staleness line, and `hook: on|off` (registered if `~/.claude/settings.json` — honouring `CLAUDE_CONFIG_DIR` — has a SessionStart command matching `[\\/]op\.py\b` and `session-start`). Exit 0.

- [ ] **Step 1: Write failing tests** (skip the git ones with `unittest.skipUnless(shutil.which("git"))`; init repos with `git -c user.email=t@t -c user.name=t`):
  - `test_no_git`: plain folder → `commits is None`, `stale False`.
  - `test_repo_no_commits`: `git init`, file untracked → `commits is None`.
  - `test_untracked_in_repo_with_commits`: one commit of another file, overview untracked → `commits is None`.
  - `test_commits_since`: commit overview, then 3 empty commits (`--allow-empty`) → `commits == 3`, `stale False`.
  - `test_stale_by_count`: 10 empty commits after → `stale True`.
  - `test_stale_by_age`: 1 commit after, `now = mtime + 8*86400` → `days == 8`, `stale True`.
  - `test_header_text`: `header_for(Staleness(8, 1, True))` contains `"8 days ago"`, `"1 commit"` and `"may be stale"`.
  - `test_status_reports_over_cap`: 2500-char summary, run `op.py status` with `cwd` there and `CLAUDE_CONFIG_DIR` = empty tmp → stdout contains `"OVER CAP"` and `"hook: off"`.
  - `test_session_start_includes_header`: committed file + 10 empty commits → `additionalContext` contains `"may be stale"`.

- [ ] **Step 2: Run, expect failures**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 3: Implement** the interfaces above and pass `header_for(staleness(...))` into `build_context` from `session-start`. Use singular "commit"/"day" when the count is 1.

- [ ] **Step 4: Run all tests, expect PASS**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 5: Commit**
  `git add overall-project/scripts/op.py overall-project/tests/test_staleness.py && git commit -m "Add staleness header and status to overall-project"`

---

### Task 3: install.py

**Files:**
- Create: `overall-project/scripts/install.py` (copy and adapt `graph-memory/scripts/install.py`; no import from graph-memory)
- Test: `overall-project/tests/test_install.py`

**Interfaces:**
- Consumes: `op.py session-start` (Task 1).
- Produces: CLI `install.py [--uninstall | --status]`. `LINK = CONFIG / "skills" / "overall-project"`, `CONFIG` from `CLAUDE_CONFIG_DIR` or `~/.claude`. One hook: `SessionStart`, matcher `startup|clear|compact`, command `<python> <LINK>/scripts/op.py session-start` (same quoting/8.3 short-name logic as graph-memory's `hook_command`), `timeout: 10`. Backup `settings.json.overall-project.bak` (first one kept). Our hook = command matching `[\\/]op\.py\b` and containing `session-start`. Self-test: run the hook in an empty temp folder, expect exit 0 and empty stdout. Final line: `New chats pick this up automatically. Run /overall-project init in a project folder to create its overview.`

- [ ] **Step 1: Write failing tests**, each running `install.py` as a subprocess with `CLAUDE_CONFIG_DIR` = a fresh temp dir:
  - `test_install_creates_link_and_hook`: exit 0; `<cfg>/skills/overall-project/SKILL.md` exists once Task 4 lands — for now assert `<cfg>/skills/overall-project/scripts/op.py` exists; settings has exactly one SessionStart entry with matcher `startup|clear|compact` whose command contains `op.py session-start`; stdout contains `self-test passed`.
  - `test_install_is_idempotent`: run twice → still one entry; second run says `already registered`.
  - `test_keeps_other_hooks`: pre-write settings with a SessionStart entry running `x/gm.py session-start` and an unrelated `"theme": "dark"` key → after install both remain, plus ours; `.overall-project.bak` exists and equals the original.
  - `test_uninstall`: install then `--uninstall` → our entry gone, `gm.py` entry kept, link gone, the repo's `overall-project/scripts/op.py` still exists.
  - `test_invalid_settings_untouched`: settings file `"{not json"` → non-zero exit, file content unchanged.
  - `test_status`: after install, `--status` stdout contains `SessionStart on`.

- [ ] **Step 2: Run, expect failures**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 3: Implement install.py** per the interface.

- [ ] **Step 4: Run all tests, expect PASS**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 5: Commit**
  `git add overall-project/scripts/install.py overall-project/tests/test_install.py && git commit -m "Add overall-project installer"`

---

### Task 4: SKILL.md, template, save procedure, READMEs

**Files:**
- Create: `overall-project/SKILL.md`, `overall-project/references/save.md`, `overall-project/assets/overview-template.md`, `overall-project/README.md`
- Modify: `README.md` (repo root): add a table row for `overall-project`
- Test: `overall-project/tests/test_docs.py`

**Interfaces:**
- Consumes: `op.py` commands `session-start --plain`, `status`; `MARKER`, `SUMMARY_CAP`; the save-procedure path in Task 1's instruction (`references/save.md`).
- Produces: `/overall-project` with `init`, `save [note]`, `status`, `help` (no argument = status + command list).

Content requirements (copy section names and rules from the spec's "The file" and "Commands" sections and the "Calls made after the builder check" section):
- **Template**: exactly the spec's file layout — title `# Project overview: {project}`, the comment line, `_Last updated: {date}_`, summary sections What it is / Stack and commands / Rules / Active work / Progress, the line `<!-- DETAILS: below this line is read on demand -->`, then Architecture / Decisions / Open questions / Log. Each section has a one-line HTML comment saying what goes there; the top comment says never write secrets.
- **SKILL.md**: frontmatter `name: overall-project`, a `description` that triggers on "/overall-project", "project overview", "handoff between sessions", "what is this project / where did we stop", and `argument-hint: "init | save [note] | status | help"`. Body under ~60 lines: what the file is, the command table, `op.py` path as `python $HOME/.claude/skills/overall-project/scripts/op.py`, and `init` steps from the spec (stop if the file exists; cheap scan of README, manifests, top-level tree, CLAUDE.md, `git log --oneline -20`, `.claude/graph-memory.md` if present; fill the template; ask the user to correct What it is and Active work before writing).
- **references/save.md**: the save procedure from the spec plus calls 1–3: re-read first; infer own slug; targeted edits only; move finished tasks to Log (keep last ~20); shortening order when summary > 2000; update date; retry on changed-file failure; report in 1–2 lines; no secrets.
- **overall-project/README.md**: what it is, install / `--status` / `--uninstall` commands, usage, how it coexists with graph-memory.

- [ ] **Step 1: Write failing tests** in `test_docs.py`:
  - `test_template_has_marker_and_fits_cap`: template's `split_summary` → marker found, summary ≤ 2000 chars.
  - `test_template_sections`: summary contains `## What it is`, `## Stack and commands`, `## Rules`, `## Active work`, `## Progress`; details contain `## Architecture`, `## Decisions`, `## Open questions`, `## Log`.
  - `test_save_md_exists_where_hook_points`: `op.SKILL_DIR / "references" / "save.md"` exists and the instruction in `build_context` names it.
  - `test_skill_frontmatter`: `SKILL.md` starts with `---`, contains `name: overall-project` and `description:`.
  - `test_root_readme_lists_skill`: root `README.md` contains `[overall-project](overall-project/)`.

- [ ] **Step 2: Run, expect failures**
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 3: Write the four docs and the README row.**

- [ ] **Step 4: Run all tests, expect PASS**; also tighten `test_install_creates_link_and_hook` to assert `SKILL.md` exists through the link.
  Run: `python -m unittest discover -s overall-project/tests -v`

- [ ] **Step 5: Commit**
  `git add overall-project README.md && git commit -m "Add overall-project skill docs and template"`

---

### Final check (after all tasks)

- [ ] Run the full suite: `python -m unittest discover -s overall-project/tests -v` → all pass.
- [ ] Ask the user before running the real installer (it edits `~/.claude/settings.json`). With their OK: `python overall-project/scripts/install.py`, then `install.py --status` shows `SessionStart on`; in this repo create a scratch `PROJECT-OVERVIEW.md` from the template in a temp folder and run `op.py session-start --plain` there to see the injected text; delete the scratch file.
- [ ] Whole-branch review (opus).
