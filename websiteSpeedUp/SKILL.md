---
name: website-speed-up
description: Make a website or web app feel much faster (perceived performance) with ten techniques - skeletons instead of spinners, optimistic updates, cache-first rendering, blur image placeholders, debounced search that cancels stale requests, virtualized lists, modern right-sized images, prefetch on hover or touch, preloaded fonts with size-matched fallbacks, and actions on pointerdown. Use whenever a site or app feels slow, sluggish, laggy or janky, someone wants it instant or snappy, or complains about spinners, content popping in, layout shift, text jumping when fonts load, search showing old results, long lists that lag, heavy images on phones or slow page switches, or asks to improve LCP, CLS or INP; also for /website-speed-up, "web chậm", "tăng tốc website", "làm web mượt hơn", even when no technique is named. Front-end only, not slow SQL or server scaling.
---

# Website Speed-Up

People judge speed by what they see, not by what the network does. A screen that shows something useful at once, and reacts the moment a finger touches it, feels fast even when the data takes just as long to arrive. Every technique here shrinks the gap between "I did something" and "the screen answered".

## The ten techniques

| # | Technique | What the user feels | Reference |
|---|---|---|---|
| 1 | Skeleton loaders, not spinners | The page is already taking shape; the wait feels shorter | [skeletons.md](references/skeletons.md) |
| 2 | Optimistic updates | Like, Send, Save happen the instant they tap | [optimistic-updates.md](references/optimistic-updates.md) |
| 3 | Cache first, refresh behind | The app opens on what they saw last time | [cache-first.md](references/cache-first.md) |
| 4 | Blur placeholders on images | Something is always there; nothing pops in | [images.md](references/images.md) |
| 5 | Debounced search, old requests cancelled | Typing stays smooth; old results never overwrite new ones | [search.md](references/search.md) |
| 6 | Virtualized long lists | A thousand rows scroll like ten | [virtualized-lists.md](references/virtualized-lists.md) |
| 7 | Modern formats at the right size | A phone never downloads a desktop photo | [images.md](references/images.md) |
| 8 | Prefetch on hover or touch start | The next screen loads before the tap lands | [prefetch.md](references/prefetch.md) |
| 9 | Preloaded fonts, size-matched fallback | Text never jumps when the real font arrives | [fonts.md](references/fonts.md) |
| 10 | Act on pointerdown, not click | About 100 ms saved on every press | [pointer-down.md](references/pointer-down.md) |

Read a reference before you implement its technique: each one has the stack-specific code, the edge cases that break the naive version, and how to check the result.

## Workflow

### 1. Find the scope

- **"The site feels slow"** (no specific symptom): audit the whole thing (step 3), then fix the highest-impact items.
- **A named symptom** ("search shows old results", "the like button is laggy"): go straight to the matching technique, then glance at its neighbours. A slow search box usually also has a spinner that should be a skeleton.
- **Building something new**: apply the relevant techniques while building, without being asked. A new feed gets a skeleton, cached data and a virtualized list from the start; it is much cheaper than retrofitting.

### 2. Learn the stack, and use what it already has

Read `package.json` (and the framework config) before writing code. The framework often does half the work already, and code written against its grain is code the team has to maintain twice.

| Stack | Reach for first |
|---|---|
| Next.js | `next/image` (`sizes`, `placeholder="blur"`, priority on the hero), `next/font` (fallback metrics are automatic), `<Link>` prefetch, `loading.tsx` for skeletons |
| Nuxt | `@nuxt/image` (`<NuxtImg>`, `<NuxtPicture>`), `@nuxtjs/fontaine`, `<NuxtLink>` prefetch |
| SvelteKit | `data-sveltekit-preload-data="hover"`, `@sveltejs/enhanced-img` |
| Astro | `<Image>` / `<Picture>`, the `prefetch` config |
| React Router / Remix | `<Link prefetch="intent">` |
| React SPA | the data layer already present (TanStack Query, SWR, RTK Query, Apollo); React 19 `useOptimistic`; `@tanstack/react-virtual` |
| Vue SPA | TanStack Query for Vue or Pinia; `@tanstack/vue-virtual` |
| Plain HTML/JS | the platform: `<picture>`, `AbortController`, `<link rel="preload">`, speculation rules |

On dependencies: prefer what is installed. Adding one small, standard library for a technique (a virtualizer, a query cache when the app has none) is fine; say so in the report. Don't replace the project's data layer to get a feature. Implement the pattern inside the one it has, since a swap touches every screen and is the user's call.

### 3. Audit (whole-site scope)

Run the audit script for a first list of likely spots:

```bash
node "<skill-dir>/scripts/audit.mjs" <project-dir>
```

It greps for patterns (spinners, `<img>` without dimensions, Google Fonts links, fetch on keystroke with no abort, tab handlers on click, and so on). It is a list of places to look, not a verdict: open each hit and confirm it before changing anything.

Then walk the flows users actually hit, in this order, because that is roughly the order of how much each one is felt:

1. **First screen**: what shows before data arrives (cache-first, skeleton), the largest image (format, size, priority), fonts (preload, fallback).
2. **Frequent actions**: like, send, save, toggle, tab switches (optimistic, pointerdown).
3. **Search and filters** (debounce, cancel, keep previous results).
4. **Long lists** (virtualize).
5. **Moving between pages** (prefetch).

### 4. Implement

One technique at a time. Read its reference, then make the change in the project's own style, naming and file layout. Keep each change small enough that the user can review it on its own.

### 5. Verify

- Run what the project has: type check, lint, tests, build. A speed-up that breaks the build is not one.
- If a browser tool is available, look at the result yourself with throttling on. Otherwise tell the user exactly how to see each change:
  - DevTools → Network → "Slow 4G", and Performance → CPU 4x slowdown, then reload: skeletons and cached data should appear at once.
  - DevTools → Network → right-click a request → Block request URL: an optimistic action should roll back and say so.
  - Lighthouse or the Performance panel: CLS for fonts and images, LCP for the hero, INP for presses.

### 6. Report

End with a short report in this shape:

```markdown
## Speed-up report

| # | Technique | Where | What changed | How to see it |
|---|---|---|---|---|
| 1 | Skeleton | src/Feed.jsx | Spinner → 6 card skeletons matching PostCard | Slow 4G, reload the feed |

**Checks run:** build ✓, tests ✓ (or what could not be run, and why)
**Skipped:** technique, and why it did not apply here
**Needs your decision:** new dependencies added, backend changes (idempotency keys, cache headers, an image CDN), anything that only the real server can fix
```

## Rules that keep the speed honest

Each technique has a naive version that makes the interface lie or break. These are the lines not to cross; the references explain each in depth.

- **A skeleton is the final layout, greyed out.** Same boxes, same heights, same count as what will appear, or the swap causes a layout shift that feels worse than the spinner did. Show it only for the first load of a region; when refreshing data already on screen, keep the old data visible.
- **Optimistic means "almost always succeeds, and can be undone".** Every optimistic change keeps a way back: on failure, restore the previous state and tell the user in words. Never do it for payments, orders, bookings or anything the server decides (stock, availability). There, give instant acknowledgement (a pressed state, inline progress) instead of a fake result.
- **Rapid repeats must end in the right state.** Send the desired state (`liked: true`) rather than "toggle", and ignore responses that are no longer the latest. Ten fast taps on Like must leave the count right.
- **Cached data belongs to one user.** Key caches by user, clear them on logout, store only what is shown on screen, never tokens. Where staleness matters (prices, balances, stock), show that the data is refreshing.
- **A stale response never wins.** Every async result checks that it is still the one the screen is waiting for, or its request is aborted. This applies to search, filters, tabs and pagination alike.
- **Something is always on screen, and it never moves.** Images and embeds reserve their space with `width`/`height` or `aspect-ratio`. Fallback fonts are metric-matched.
- **The hero image is never lazy.** The largest image above the fold loads eagerly with high fetch priority. A blur placeholder there is fine, lazy-loading it is not.
- **Prefetch only what is safe to fetch twice.** GET requests with no side effects: never logout, delete or add-to-cart links. Skip prefetching when the user has Save-Data on or a 2G connection.
- **Pointerdown is for cheap, reversible, non-scrolling targets.** Tabs, toggles, menus, segmented controls. Not destructive actions (pressing and sliding off is how people cancel), not links people open in a new tab, not items inside a touch-scrolled list. Keyboard and screen readers must still work through `click`.
- **Virtualize when the list is long or heavy.** Below a few hundred simple rows, `content-visibility: auto` is usually enough and keeps Ctrl+F and accessibility intact.

## Perceived speed is not a substitute for real speed

These techniques make waiting feel shorter; they don't make a 4-second API fast. When you find a genuinely slow endpoint, a huge bundle, or a render that blocks the main thread, fix it if it is in scope and name it in the report if it is not. The goal is a site that is fast and also feels fast.
