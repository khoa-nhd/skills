#!/usr/bin/env node
// Perceived-performance audit: greps a front-end project for places where the ten
// website-speed-up techniques probably apply. Hints, not verdicts: open each one.
//
// Usage: node audit.mjs [project-dir] [--json] [--max N]

import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const json = args.includes('--json');
const maxIdx = args.indexOf('--max');
const MAX_PER_CHECK = maxIdx >= 0 ? Number(args[maxIdx + 1]) || 12 : 12;
const root = path.resolve(args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--max') ?? '.');

const SKIP_DIRS = new Set([
  'node_modules', '.git', '.next', '.nuxt', '.svelte-kit', '.astro', '.output', '.vercel',
  'dist', 'build', 'out', 'coverage', 'vendor', '.turbo', '.cache', 'storybook-static',
]);
const CODE_EXT = new Set(['.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.vue', '.svelte', '.astro', '.html', '.htm', '.css', '.scss', '.sass', '.less']);
const IMAGE_EXT = new Set(['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tif', '.tiff']);
const MODERN_IMAGE_EXT = new Set(['.webp', '.avif']);
const BIG_IMAGE_BYTES = 300 * 1024;

// ---------- collect files ----------
const codeFiles = [];
const images = [];
let modernImages = 0;
(function walk(dir) {
  let entries;
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const e of entries) {
    if (e.name.startsWith('.') && e.isDirectory() && e.name !== '.storybook') continue;
    const full = path.join(dir, e.name);
    if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) walk(full); continue; }
    const ext = path.extname(e.name).toLowerCase();
    if (CODE_EXT.has(ext)) codeFiles.push(full);
    else if (IMAGE_EXT.has(ext)) images.push({ file: full, size: fs.statSync(full).size });
    else if (MODERN_IMAGE_EXT.has(ext)) modernImages++;
  }
})(root);

const rel = (f) => path.relative(root, f).split(path.sep).join('/');
const read = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
const sources = codeFiles.map((file) => ({ file, text: read(file) })).filter((s) => s.text.length < 2_000_000);
const allText = sources.map((s) => s.text).join('\n');

// ---------- stack ----------
const deps = {};
for (const pj of findPackageJsons(root)) {
  try {
    const p = JSON.parse(read(pj));
    Object.assign(deps, p.dependencies, p.devDependencies);
  } catch { /* ignore */ }
}
function findPackageJsons(dir, depth = 0, out = []) {
  if (depth > 3) return out;
  let entries;
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return out; }
  for (const e of entries) {
    if (e.isFile() && e.name === 'package.json') out.push(path.join(dir, e.name));
    else if (e.isDirectory() && !SKIP_DIRS.has(e.name) && !e.name.startsWith('.')) findPackageJsons(path.join(dir, e.name), depth + 1, out);
  }
  return out;
}
const has = (...names) => names.some((n) => n in deps);
const stack = {
  framework:
    has('next') ? 'Next.js' : has('nuxt') ? 'Nuxt' : has('@sveltejs/kit') ? 'SvelteKit' : has('astro') ? 'Astro'
    : has('@remix-run/react', '@react-router/dev') ? 'Remix / React Router' : has('react') ? 'React'
    : has('vue') ? 'Vue' : has('svelte') ? 'Svelte' : has('@angular/core') ? 'Angular'
    : Object.keys(deps).length ? 'unknown (package.json present)' : 'plain HTML/JS (no package.json)',
  dataCache: ['@tanstack/react-query', '@tanstack/vue-query', '@tanstack/svelte-query', 'react-query', 'swr', '@apollo/client', 'urql', '@reduxjs/toolkit', 'pinia'].filter((d) => d in deps),
  virtualizer: ['@tanstack/react-virtual', '@tanstack/vue-virtual', '@tanstack/svelte-virtual', 'react-window', 'react-virtualized', 'react-virtuoso', 'vue-virtual-scroller', 'svelte-virtual-list'].filter((d) => d in deps),
  imagePipeline: ['next', '@nuxt/image', 'astro', '@sveltejs/enhanced-img', 'sharp', 'vite-imagetools', '@unpic/react'].filter((d) => d in deps),
  fontTooling: ['@nuxtjs/fontaine', 'fontaine', '@capsizecss/core', '@fontsource-variable/inter'].filter((d) => d in deps).concat(/next\/font/.test(allText) ? ['next/font'] : []),
};

// ---------- checks ----------
const findings = [];
function add(technique, check, file, line, snippet, hint) {
  findings.push({ technique, check, file: rel(file), line, snippet: snippet.trim().slice(0, 140), hint });
}
function scanLines(re, technique, check, hint, { filter = () => true, fileFilter = () => true } = {}) {
  for (const { file, text } of sources) {
    if (!fileFilter(file, text)) continue;
    const lines = text.split(/\r?\n/);
    lines.forEach((l, i) => {
      if (re.test(l) && filter(l, lines, i, text)) add(technique, check, file, i + 1, l, hint);
    });
  }
}
const isMarkupFile = (f) => /\.(jsx|tsx|vue|svelte|astro|html?|js|ts)$/i.test(f);
const isStyleFile = (f) => /\.(css|scss|sass|less|vue|svelte|astro|html?)$/i.test(f);
const near = (lines, i, before, after) => lines.slice(Math.max(0, i - before), i + after + 1).join('\n');

// 1. Spinners in content areas
scanLines(
  /\b(Spinner|CircularProgress|ActivityIndicator|Loader2|LoadingSpinner|Spin)\b|animate-spin|class(Name)?\s*=\s*["'{`][^"'`]*\b(spinner|loader)\b|>\s*Loading(\.\.\.|…)?\s*</,
  1, 'spinner', 'Spinner or "Loading…" text: if it stands in for content, replace it with a skeleton of that content.',
  { fileFilter: isMarkupFile, filter: (l) => !/^\s*(\/\/|\*|import\b)/.test(l) },
);

// 2. Actions that wait for the server before the UI changes
scanLines(
  /(?:function\s+|(?:const|let|var)\s+|^\s*(?:async\s+)?)(?:handle|on|toggle|do|submit)?(?:Like|Unlike|Favou?rite|Follow|Bookmark|Vote|Upvote|Star|Send|SendMessage|AddComment|Pin|Archive|Save)\w*\s*(?:=\s*(?:async\s*)?(?:\(|\w+\s*=>|function)|\()/,
  2, 'action-awaits-server', 'Action handler: if the UI only changes after `await`, make it optimistic (apply, send, roll back on failure).',
  {
    fileFilter: isMarkupFile,
    filter: (l, lines, i) => {
      const body = near(lines, i, 0, 15);
      if (!/\bawait\b|\.then\(/.test(body)) return false;                       // nothing async
      if (!/\bset[A-Z]\w*\(|\.value\s*=|innerHTML|textContent|classList|render\w*\(|dispatch\(|commit\(/.test(body)) return false; // API layer, no UI
      return !/onMutate|useOptimistic|optimisticData|updateQueryData/.test(near(lines, i, 2, 25));
    },
  },
);
scanLines(
  /disabled=\{\s*(is)?(Pending|Loading|Saving|Sending|Submitting|liking|sending|saving|loading|pending)\b/,
  2, 'button-disabled-while-pending', 'Button disabled while a request runs: for likes, follows and messages, show the result at once instead.',
  { fileFilter: isMarkupFile },
);

// 3. Fetch on mount with no cache layer
if (!stack.dataCache.length) {
  for (const { file, text } of sources) {
    if (!/\.(jsx|tsx|js|ts|vue|svelte)$/.test(file)) continue;
    const lines = text.split(/\r?\n/);
    lines.forEach((l, i) => {
      if (/\b(useEffect|onMounted|onMount|componentDidMount)\b/.test(l) && /\bfetch\s*\(|\baxios\b|\$fetch|\.then\(|\bawait\s+[\w.]+\(/.test(near(lines, i, 0, 8))) {
        add(3, 'fetch-on-mount-no-cache', file, i + 1, l, 'Data fetched on mount with no cache: a revisit starts from nothing. Show the last data first and refresh behind (stale-while-revalidate).');
      }
    });
  }
}

// 4 + 7. Images
for (const { file, text } of sources) {
  if (!isMarkupFile(file)) continue;
  const lines = text.split(/\r?\n/);
  const re = /<img\b[^>]*>/gis;
  let m;
  while ((m = re.exec(text))) {
    const tag = m[0];
    const line = text.slice(0, m.index).split(/\r?\n/).length;
    const problems = [];
    if (!/\bwidth\s*=/.test(tag) || !/\bheight\s*=/.test(tag)) problems.push('no width/height (layout shift)');
    if (!/\bsrc[sS]et\s*=/.test(tag) && !/<source\b/i.test(near(lines, line - 1, 6, 0))) problems.push('no srcset (one size for every screen)');
    if (!/\bloading\s*=/.test(tag) && !/fetch[pP]riority/.test(tag)) problems.push('no loading/fetchpriority (lazy below the fold, high priority for the hero)');
    if (/\.(jpe?g|png)\b/i.test(tag) && !/<source\b[^>]*(avif|webp)/i.test(near(lines, line - 1, 8, 0))) problems.push('JPEG/PNG with no AVIF/WebP source');
    const snippet = tag.replace(/\s+/g, ' ');
    const space = problems.filter((p) => /width\/height|loading/.test(p));
    const sizing = problems.filter((p) => /srcset|AVIF/.test(p));
    if (space.length) add(4, 'img-space', file, line, snippet, `${space.join('; ')}; and nothing on screen until it loads (add a blur or colour placeholder)`);
    if (sizing.length) add(7, 'img-format-size', file, line, snippet, sizing.join('; '));
  }
  if (stack.framework === 'Next.js') {
    lines.forEach((l, i) => {
      if (/<Image\b/.test(l)) {
        const tag = near(lines, i, 0, 10).split(/\/>|<\/Image>/)[0];
        const p = [];
        if (!/\bsizes\s*=/.test(tag) && !/\bwidth=\{?\d/.test(tag)) p.push('no sizes');
        if (!/placeholder\s*=/.test(tag)) p.push('no placeholder');
        if (p.length) add(4, 'next-image', file, i + 1, l, `next/image with ${p.join(', ')}: add sizes so phones get small files, placeholder="blur" so nothing pops in.`);
      }
    });
  }
}
for (const img of images) {
  if (img.size > BIG_IMAGE_BYTES) add(7, 'large-image-file', img.file, 0, `${(img.size / 1024 / 1024).toFixed(2)} MB`, 'Large image file: serve AVIF/WebP variants at several widths instead.');
}
if (images.length && !modernImages && !stack.imagePipeline.length) {
  findings.push({ technique: 7, check: 'no-modern-formats', file: '(project)', line: 0, snippet: `${images.length} JPEG/PNG files, no .webp/.avif, no image pipeline`, hint: 'No modern image formats anywhere: add an image pipeline or generate AVIF/WebP variants.' });
}

// 5. Search without debounce / abort
for (const { file, text } of sources) {
  if (!/\.(jsx|tsx|js|ts|mjs|vue|svelte|html?)$/.test(file)) continue;
  const lines = text.split(/\r?\n/);
  lines.forEach((l, i) => {
    const isInputHandler = /addEventListener\(\s*['"](input|keyup|keydown|keypress)['"]|\bon(Change|Input|KeyUp|KeyDown)\s*=|@(input|keyup)\b|v-model|bind:value|on:input/.test(l);
    if (!isInputHandler) return;
    const ctx = near(lines, i, 2, 20);
    if (!/(search|query|filter|keyword|\bq\b)/i.test(ctx)) return;
    if (!/\b(fetch|axios|\$fetch|api\.\w+|useQuery|useSWR)\b/.test(ctx) && !/\b(fetch|axios)\s*\(/.test(text)) return;
    const missing = [];
    if (!/debounce|setTimeout|useDebounce|useDeferredValue|throttle/i.test(text)) missing.push('debounce');
    if (!/AbortController|signal|useQuery|useSWR|switchMap/.test(text)) missing.push('request cancellation');
    if (/keyup|keydown|keypress/.test(l)) missing.push('the `input` event (keyup misses paste and autocomplete)');
    if (missing.length) add(5, 'search-input', file, i + 1, l, `Search input with no ${missing.join(', no ')}: older responses can overwrite newer ones.`);
  });
}

// 6. Long lists without virtualization
if (!stack.virtualizer.length) {
  scanLines(
    /\b(posts|items|rows|messages|results|products|users|comments|entries|records|orders|notifications|list|data)\??\.map\(\s*\(?\s*\w+/,
    6, 'list-render', 'List rendered in full: if it can reach hundreds of rows, virtualize it (or use content-visibility: auto).',
    { fileFilter: (f) => /\.(jsx|tsx)$/.test(f), filter: (l, lines, i) => /<\w/.test(near(lines, i, 0, 3)) },
  );
  scanLines(/v-for\s*=\s*["']\s*\(?\w+/, 6, 'list-render', 'v-for list: virtualize if it can reach hundreds of rows.', { fileFilter: (f) => f.endsWith('.vue') });
  scanLines(/\{#each\s+\w+/, 6, 'list-render', '{#each} list: virtualize if it can reach hundreds of rows.', { fileFilter: (f) => f.endsWith('.svelte') });
  scanLines(/[?&](limit|per_?page|pageSize|take)=(\d{3,})/, 6, 'large-page-size', 'Requests hundreds of items at once: virtualize, or page and load as the user scrolls.');
}

// 8. Prefetch
if (stack.framework === 'Next.js') {
  scanLines(/<a\s[^>]*href=["'{]\s*["'`]?\/(?!\/)/, 8, 'plain-anchor', 'Internal link as plain <a>: use next/link so the next page is prefetched.', { fileFilter: (f) => /\.(jsx|tsx)$/.test(f) });
  scanLines(/prefetch=\{false\}/, 8, 'prefetch-off', 'Link prefetch turned off: if this is to save data, prefetch on hover/touchstart with router.prefetch instead.');
} else if (/plain HTML/.test(stack.framework) || stack.framework.startsWith('unknown')) {
  const htmlFiles = sources.filter((s) => /\.html?$/.test(s.file));
  const links = htmlFiles.reduce((n, s) => n + (s.text.match(/<a\s[^>]*href=["']\/(?!\/)/g) || []).length, 0);
  if (htmlFiles.length > 1 && !/speculationrules|rel=["']prefetch/.test(allText)) {
    findings.push({ technique: 8, check: 'no-prefetch', file: '(project)', line: 0, snippet: `${htmlFiles.length} HTML pages, ${links} internal links, no prefetch`, hint: 'Multi-page site with no prefetching: add speculation rules (moderate) plus a hover/touchstart fallback.' });
  }
} else if (stack.framework === 'React' && has('react-router', 'react-router-dom')) {
  if (!/prefetch=["']intent/.test(allText)) findings.push({ technique: 8, check: 'router-no-prefetch', file: '(project)', line: 0, snippet: 'react-router without prefetch="intent"', hint: 'Prefetch route chunks and data on hover/touchstart.' });
}

// 9. Fonts
scanLines(/fonts\.googleapis\.com|fonts\.bunny\.net|use\.typekit\.net/, 9, 'third-party-font-css',
  stack.framework === 'Next.js' ? 'Third-party font stylesheet: switch to next/font (self-hosted, preloaded, size-matched fallback).' : 'Third-party font stylesheet: self-host the WOFF2, preload it, and add a size-matched fallback face.');
const hasFontFace = /@font-face/.test(allText);
if (hasFontFace) {
  scanLines(/@font-face/, 9, 'font-face', 'Check this @font-face: font-display set? preloaded? metric-matched fallback?', {
    fileFilter: isStyleFile,
    filter: (l, lines, i) => {
      const block = near(lines, i, 0, 12).split('}')[0];
      return !/font-display/.test(block) && !/size-adjust|ascent-override/.test(block) && !/local\(/.test(block);
    },
  });
  if (!/rel=["']preload["'][^>]*as=["']font|as=["']font["'][^>]*rel=["']preload/.test(allText) && !stack.fontTooling.includes('next/font')) {
    findings.push({ technique: 9, check: 'no-font-preload', file: '(project)', line: 0, snippet: '@font-face declared, no <link rel="preload" as="font">', hint: 'Preload the one or two font files used above the fold (with crossorigin).' });
  }
  if (!/size-adjust|ascent-override/.test(allText) && !stack.fontTooling.length) {
    findings.push({ technique: 9, check: 'no-fallback-metrics', file: '(project)', line: 0, snippet: 'No size-adjust / ascent-override anywhere', hint: 'Add a metric-matched fallback @font-face so text does not jump when the font swaps in.' });
  }
}

// 10. Tabs, toggles and menus that act on click (JSX elements may span several lines)
for (const { file, text } of sources) {
  if (!/\.(jsx|tsx|vue|svelte)$/.test(file)) continue;
  const re = /<([A-Za-z][\w.]*)\b((?:[^<>{}"']|"[^"]*"|'[^']*'|\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})*)>/g;
  let m;
  while ((m = re.exec(text))) {
    const [, tag, attrs] = m;
    if (!/(onClick|@click|on:click)\b/.test(attrs) || /onPointerDown|@pointerdown|on:pointerdown/.test(attrs)) continue;
    const isTarget = /role=["'](tab|switch|menuitem)["']/.test(attrs) || /^(Tab|Toggle|Switch|SegmentedControl|MenuTrigger)$/.test(tag)
      || /class(Name)?=[^>]*\b(tab|toggle|segment|switch|menu-trigger)\b/.test(attrs);
    if (!isTarget) continue;
    const line = text.slice(0, m.index).split(/\r?\n/).length;
    add(10, 'click-on-tab', file, line, m[0].replace(/\s+/g, ' '), 'Tab/toggle acting on click: act on pointerdown (keep click for keyboard) to save ~100 ms per press.');
  }
}
scanLines(/addEventListener\(\s*['"]click['"]/, 10, 'click-listener', 'Click listener: if this is a tab, toggle or menu, act on pointerdown instead.', {
  fileFilter: (f) => /\.(js|ts|mjs|html?)$/.test(f),
  filter: (l, lines, i) => /tab|toggle|menu|segment|switch/i.test(near(lines, i, 3, 1)),
});
if (!/touch-action\s*:\s*manipulation/.test(allText) && sources.some((s) => isStyleFile(s.file))) {
  findings.push({ technique: 10, check: 'no-touch-action', file: '(project)', line: 0, snippet: 'No touch-action: manipulation', hint: 'Add touch-action: manipulation to buttons and links so taps never wait for double-tap zoom.' });
}

// ---------- output ----------
const NAMES = {
  1: 'Skeleton loaders, not spinners', 2: 'Optimistic updates', 3: 'Cache first, refresh behind',
  4: 'Blur placeholders / reserved image space', 5: 'Debounced search, cancelled requests', 6: 'Virtualized long lists',
  7: 'Modern formats at the right size', 8: 'Prefetch on hover / touch start', 9: 'Preloaded fonts, matched fallback',
  10: 'Act on pointerdown',
};

if (json) {
  console.log(JSON.stringify({ root, stack, files: codeFiles.length, findings }, null, 2));
} else {
  console.log(`Perceived-performance audit: ${root}`);
  console.log(`Stack: ${stack.framework}`
    + ` | data cache: ${stack.dataCache.join(', ') || 'none'}`
    + ` | virtualizer: ${stack.virtualizer.join(', ') || 'none'}`
    + ` | images: ${stack.imagePipeline.join(', ') || 'none'}`
    + ` | fonts: ${stack.fontTooling.join(', ') || 'none'}`);
  console.log(`Scanned ${codeFiles.length} code files, ${images.length} raster images.\n`);
  for (let t = 1; t <= 10; t++) {
    const hits = findings.filter((f) => f.technique === t);
    if (!hits.length) { console.log(`[${t}] ${NAMES[t]}: no hints`); continue; }
    console.log(`[${t}] ${NAMES[t]}: ${hits.length} hint${hits.length > 1 ? 's' : ''}`);
    for (const h of hits.slice(0, MAX_PER_CHECK)) {
      console.log(`    ${h.file}${h.line ? `:${h.line}` : ''}  ${h.snippet}`);
      console.log(`      → ${h.hint}`);
    }
    if (hits.length > MAX_PER_CHECK) console.log(`    … ${hits.length - MAX_PER_CHECK} more (--max N or --json to see all)`);
  }
  console.log('\nThese are places to look, not verdicts. Confirm each one in the code before changing it.');
}
