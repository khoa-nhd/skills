# skills

My personal collection of skills for [Claude Code](https://claude.com/claude-code). Each folder is one skill: a `SKILL.md` with instructions for Claude, plus any scripts, references and tests it needs.

## Skills

| Skill | What it does |
|---|---|
| [graph-memory](graph-memory/) | Per-folder project memory built on graphify: a code knowledge graph plus a short notes file. `/graph-memory use <task>` codes graph-first: it checks the context is complete before editing and verifies with a build or tests. Saves tokens without hurting code quality, and new chats continue the work without re-reading the codebase. Other commands: `init`, `update`, `status`, `ask`, `impact`, `save`, `resume`, `remove`. |
| [overall-project](overall-project/) | One plain `PROJECT-OVERVIEW.md` per project: what it is, stack and commands, rules, active work and where each task stopped, progress, decisions. A global SessionStart hook injects its short summary into every new chat, so a new session continues the work instead of starting from scratch. Parallel sessions each keep their own Active work line. No graph, no dependencies. |
| [codemode](codemode/) | Batches predictable multi-file work into one JavaScript script with undo, permission-aware guardrails, and a compact report. Works anywhere Claude Code has Bash, including the Desktop app. |
| [master-ui](masterUI/) | One entry point for UI work: builds new landing pages and improves existing app UI by running ui-ux-pro-max, Hallmark, Design Motion Principles and Impeccable in a fixed pipeline, with one DESIGN.md as the source of truth. Installs any missing design skill into the project's own `.claude/skills` on first use. |
| [saas-ads](saas-ads/) | Makes premium, cinematic SaaS-style promo videos (16:9 and 9:16) for any app or website in Remotion, from the product's real UI: story structure, continuous-camera transitions, polish checklist, beat-synced music and sound design, plus a component kit and scripts for capture, music analysis, scoring and review sheets. |
| [website-speed-up](websiteSpeedUp/) | Makes a website or web app feel much faster: skeletons instead of spinners, optimistic updates, cache-first rendering, blur image placeholders, debounced search that cancels stale requests, virtualized lists, right-sized AVIF/WebP images, prefetch on hover/touch, preloaded fonts with size-matched fallbacks, and actions on pointerdown. Ships a dependency-free audit script. |

## Using a skill

Claude Code loads skills from `~/.claude/skills/<name>/`. To use one from this repo, link or copy its folder there, under the skill's name (the first column above): `masterUI/` goes in as `master-ui`, `websiteSpeedUp/` as `website-speed-up`. Some skills ship their own installer; graph-memory does:

```bash
python graph-memory/scripts/install.py
```

Each skill's own README has the details.
