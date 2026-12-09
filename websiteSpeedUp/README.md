# website-speed-up

Makes a website or web app *feel* much faster. People judge speed by what they see, so the skill closes the gap between "I tapped" and "the screen answered" with ten techniques:

| # | Technique | What the user feels |
|---|---|---|
| 1 | Skeleton loaders instead of spinners | The page is already taking shape |
| 2 | Optimistic updates | Like and Send happen instantly, sync in the background |
| 3 | Cache first, refresh behind | The app opens on what they saw last time |
| 4 | Blur placeholders on images | Something is always on screen, nothing pops in |
| 5 | Debounced search that cancels old requests | Stale results never overwrite new ones |
| 6 | Virtualized long lists | A thousand rows scroll like ten |
| 7 | Modern image formats at the right size | A phone never downloads a desktop photo |
| 8 | Prefetch on hover or touch start | The next screen loads before the tap lands |
| 9 | Preloaded fonts with a size-matched fallback | Text never jumps when the font arrives |
| 10 | Act on pointerdown, not click | ~100 ms saved on every press |

Each technique comes with the guardrails that keep it honest: rollback for optimistic updates, per-user caches cleared on logout, no prefetching of side-effect links, keyboard support kept when acting on pointerdown, and so on.

## How it works

1. Finds the scope: whole-site audit, one named symptom, or new code being built.
2. Reads the stack and uses what it already offers (`next/image`, `next/font`, TanStack Query, SvelteKit preload, …) before adding anything.
3. Runs `scripts/audit.mjs` for a first list of likely spots, then confirms each in the code.
4. Implements one technique at a time from `references/`.
5. Verifies with the project's own checks and says how to see each change with DevTools throttling.
6. Ends with a report: what changed where, what was skipped, what needs your decision.

## Files

- [SKILL.md](SKILL.md): the workflow and the rules.
- [references/](references/): one file per technique (images.md covers 4 and 7), with code for plain JS, React, Next.js, Vue/Nuxt, SvelteKit and Astro.
- [scripts/audit.mjs](scripts/audit.mjs): dependency-free scanner (Node 18+).
- [evals/](evals/): three test cases in the `claude plugin eval` layout.

## The audit script

```bash
node scripts/audit.mjs <project-dir>            # grouped by technique, 12 hints per check
node scripts/audit.mjs <project-dir> --max 50   # show more per check
node scripts/audit.mjs <project-dir> --json     # everything, machine-readable
```

It detects the stack (framework, data cache, virtualizer, image and font tooling) and greps for likely spots: spinners standing in for content, action handlers that change the UI only after `await`, fetch-on-mount with no cache, `<img>` without dimensions, `srcset` or modern formats, image files over 300 KB, search inputs with no debounce or abort, long lists with no virtualizer, plain `<a>` links in Next.js, third-party font stylesheets and `@font-face` with no preload or fallback metrics, and tabs or toggles acting on `click`. Every hit is a place to look, not a verdict.

## Test cases

| Case | Project | What it checks |
|---|---|---|
| [react-feed-feels-slow](evals/react-feed-feels-slow/) | Vite + React 19 feed | Skeleton instead of spinner, optimistic like with rollback, 2,000-post list virtualized, images reserve space, tabs act on press |
| [search-shows-stale-results](evals/search-shows-stale-results/) | Plain HTML/JS docs search | Debounce, abort the previous request, stale responses never render, old results stay visible while loading |
| [nextjs-landing-fonts-hero](evals/nextjs-landing-fonts-hero/) | Next.js 15 landing page | `next/font` instead of Google Fonts, hero via `next/image` with `sizes`, AVIF/WebP, priority and blur, nav via `next/link` |

Each case still has only its placeholder grader (the expected outcome as one statement). To run them with Claude Code from this folder (real, billed model runs):

```bash
claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

## Install

Link this folder into Claude Code's skills folder under the name `website-speed-up`:

```bash
# macOS / Linux
ln -s "$(pwd)/websiteSpeedUp" ~/.claude/skills/website-speed-up
```

```powershell
# Windows
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\website-speed-up" -Target "$PWD\websiteSpeedUp"
```

Then ask things like "my feed feels sluggish", "search shows old results", "the headline jumps when the font loads", "web chậm quá, tăng tốc giúp mình", or run `/website-speed-up`.

### claude.ai

Package the folder with skill-creator's `package_skill.py` (it leaves out `evals/`) and upload the resulting `website-speed-up.skill` where you manage your skills. Stage it under a folder named `website-speed-up` first, since the package takes the folder's name.
