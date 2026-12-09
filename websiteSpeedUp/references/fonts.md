# Preloaded fonts with a size-matched fallback

Web fonts arrive after the HTML and CSS. Until then the browser either shows nothing (invisible text) or shows a fallback font, and when the real font swaps in, every line reflows because the fallback is a different width and height. Preloading makes the font arrive sooner; a metric-matched fallback makes the swap invisible.

## The three moves

1. **Self-host the font** in WOFF2, on your own origin. A third-party font host means extra DNS, connection and CSS round trips before the font file even starts. Subset to the scripts you need (Latin, Vietnamese, …); a variable font often replaces several weight files.
2. **Preload the one or two files used above the fold** (usually the body font's regular weight and the heading font):
   ```html
   <link rel="preload" href="/fonts/inter-var.woff2" as="font" type="font/woff2" crossorigin>
   ```
   `crossorigin` is required even on the same origin, or the preload is wasted and the font downloads twice. Preloading every weight defeats the point: it competes with the hero image and CSS.
3. **Declare a fallback face whose metrics match** the web font, with `size-adjust`, `ascent-override`, `descent-override` and `line-gap-override`, and put it right after the web font in the stack.

Use `font-display: swap` so text shows immediately in the fallback. With a matched fallback the swap is barely visible. (`font-display: optional` avoids any swap by keeping the fallback when the font is late; good for body text if you'd rather never see a change.)

## Plain CSS

```css
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-var.woff2') format('woff2');
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}

/* Arial, reshaped to take up the same space as Inter. These values are what next/font
   generates for Inter over Arial; compute your own for other fonts (see below). */
@font-face {
  font-family: 'Inter Fallback';
  src: local('Arial'), local('ArialMT');
  ascent-override: 90.2%;
  descent-override: 22.48%;
  line-gap-override: 0%;
  size-adjust: 107.4%;
}

body {
  font-family: 'Inter', 'Inter Fallback', system-ui, sans-serif;
}
```

Android has no Arial. For a matched fallback there too, add a second fallback face on `local('Roboto')` with its own computed values, listed after the Arial one.

## Computing the override values

Don't guess them. Options, from least to most work:

- **Next.js `next/font`** does it automatically (`adjustFontFallback` is on by default).
- **Nuxt**: `@nuxtjs/fontaine`. **Vite / webpack / Astro**: the `fontaine` plugin. Both read the font file and inject the fallback `@font-face` for you.
- **Capsize**: `@capsizecss/metrics` has metrics for Google and system fonts, and `createFontStack` from `@capsizecss/core` prints the fallback `@font-face` rules:
  ```js
  import { createFontStack } from '@capsizecss/core';
  import inter from '@capsizecss/metrics/inter';
  import arial from '@capsizecss/metrics/arial';
  console.log(createFontStack([inter, arial]).fontFaces);
  ```
- **By hand**, from the font's metrics (`unitsPerEm`, `ascent`, `descent`, `lineGap`, average character width): `size-adjust = webAvgWidth / fallbackAvgWidth` (both relative to their `unitsPerEm`), and each override = web metric / web `unitsPerEm` / size-adjust.

## Next.js: `next/font`

```tsx
// app/layout.tsx
import { Inter } from 'next/font/google';

const inter = Inter({ subsets: ['latin'], display: 'swap', variable: '--font-inter' });

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={inter.variable}>
      <body>{children}</body>
    </html>
  );
}
```

```css
/* globals.css */
body { font-family: var(--font-inter), system-ui, sans-serif; }
```

`next/font/google` downloads the font at build time and serves it from your origin, preloads it, and generates the size-adjusted fallback. Remove any `<link href="https://fonts.googleapis.com/...">` and `@import url(https://fonts.googleapis.com/...)` the project had; otherwise the font loads twice. For your own font files, `next/font/local`.

Using Tailwind with the variable: `fontFamily: { sans: ['var(--font-inter)', ...defaultTheme.fontFamily.sans] }` (v3 config), or `--font-sans: var(--font-inter), ...` in the `@theme` block (v4).

## Staying on Google Fonts (if self-hosting isn't possible)

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
```

…and still add the metric-matched fallback face in your own CSS. Ask for only the weights in use; every weight is another file.

## Icon fonts

An icon font that hasn't loaded shows empty boxes or ligature text ("shopping_cart") that then collapses. Prefer inline SVG icons. If the icon font stays, give icon containers fixed width and height so nothing reflows.

## Check it

- DevTools → Network: the font requests start early (near the top of the waterfall), each file once.
- Throttle to "Slow 4G" and reload: the text appears at once in the fallback and the swap moves nothing. Lines break in the same places before and after.
- Performance panel / Lighthouse: no layout shift attributed to text when the font loads; CLS ≈ 0 from fonts.
