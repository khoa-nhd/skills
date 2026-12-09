# Images: blur placeholders, modern formats, the right size

Two techniques live here because they touch the same tag:

- **Blur placeholders** (technique 4): something is always on screen, so nothing pops in.
- **Modern formats at the right size** (technique 7): a phone never downloads a desktop photo.

## The checklist for every `<img>`

1. **Reserve the space**: `width` and `height` attributes (the browser derives the aspect ratio), or CSS `aspect-ratio`. No reserved space means a layout shift when it loads.
2. **Right size**: `srcset` with several widths plus `sizes` describing the slot, so the browser picks the smallest file that is sharp on this screen.
3. **Right format**: AVIF first, WebP next, JPEG/PNG as the fallback, via `<picture>` or an image CDN that negotiates by the `Accept` header.
4. **Right priority**:
   - The hero / largest image above the fold (the LCP element): `loading="eager"` (the default), `fetchpriority="high"`, never lazy. Preload it if it is set in CSS or discovered late.
   - Everything below the fold: `loading="lazy" decoding="async"`.
5. **A placeholder**: a blurred tiny version or the image's dominant colour in the reserved box, then a short fade to the real image.
6. **Real `alt` text**, or `alt=""` for decorative images.

## How big should the files be?

Generate widths that cover common slots: 320, 640, 960, 1280, 1920 (drop the ones larger than the original). Rough quality settings that hold up: AVIF q≈50, WebP q≈75, JPEG q≈75–80 (mozjpeg). A 4000 px, 3.8 MB JPEG hero typically becomes a 640 px AVIF of 40–80 KB for phones.

`sizes` must describe the real layout, or the browser picks wrong. Examples:

- Full-width hero: `sizes="100vw"`
- Two columns on desktop, one on mobile: `sizes="(min-width: 768px) 50vw, 100vw"`
- A card grid capped at 1200 px with 3 columns: `sizes="(min-width: 1200px) 400px, (min-width: 768px) 33vw, 100vw"`

## Plain HTML

```html
<div class="img-frame" style="aspect-ratio: 4 / 3; background-image: url('data:image/webp;base64,UklGR…');">
  <picture>
    <source type="image/avif"
            srcset="/img/beach-640.avif 640w, /img/beach-1280.avif 1280w, /img/beach-1920.avif 1920w"
            sizes="(min-width: 768px) 50vw, 100vw">
    <source type="image/webp"
            srcset="/img/beach-640.webp 640w, /img/beach-1280.webp 1280w, /img/beach-1920.webp 1920w"
            sizes="(min-width: 768px) 50vw, 100vw">
    <img src="/img/beach-1280.jpg"
         srcset="/img/beach-640.jpg 640w, /img/beach-1280.jpg 1280w, /img/beach-1920.jpg 1920w"
         sizes="(min-width: 768px) 50vw, 100vw"
         width="1920" height="1440" alt="Empty beach at sunrise"
         loading="lazy" decoding="async"
         class="fade-in" onload="this.classList.add('is-loaded')">
  </picture>
</div>
```

```css
.img-frame { background-size: cover; background-position: center; overflow: hidden; }
.img-frame img { display: block; width: 100%; height: 100%; object-fit: cover; }
.fade-in { opacity: 0; transition: opacity .3s ease; }
.fade-in.is-loaded { opacity: 1; }
@media (prefers-reduced-motion: reduce) { .fade-in { transition: none; } }
```

The tiny placeholder (16–32 px wide, a few hundred bytes as base64) is blurry enough when stretched by `background-size: cover`; add `filter: blur(16px)` on a pseudo-element if you want it softer. A solid dominant colour (`background-color: #c9b8a0`) is a fine cheaper alternative. Other placeholder encodings, BlurHash and ThumbHash, store a ~30-byte string and decode it to a canvas or data URL on the client.

For the hero, drop `loading="lazy"` and the fade, and add `fetchpriority="high"`. The fade delays the moment the LCP image counts as painted.

If the hero is a CSS background, preload it so the browser doesn't discover it late:

```html
<link rel="preload" as="image" fetchpriority="high"
      imagesrcset="/img/hero-640.avif 640w, /img/hero-1280.avif 1280w, /img/hero-1920.avif 1920w"
      imagesizes="100vw" type="image/avif">
```

### Generating the files (sharp)

```js
// scripts/images.mjs: node scripts/images.mjs public/hero.jpg
import sharp from 'sharp';
import path from 'node:path';

const src = process.argv[2];
const base = src.replace(/\.[^.]+$/, '');
const { width: original } = await sharp(src).metadata();

for (const w of [640, 1280, 1920].filter((w) => w <= original)) {
  const img = sharp(src).resize({ width: w });
  await img.clone().avif({ quality: 50 }).toFile(`${base}-${w}.avif`);
  await img.clone().webp({ quality: 75 }).toFile(`${base}-${w}.webp`);
  await img.clone().jpeg({ quality: 78, mozjpeg: true }).toFile(`${base}-${w}.jpg`);
}
const tiny = await sharp(src).resize({ width: 24 }).webp({ quality: 40 }).toBuffer();
console.log(path.basename(src), 'placeholder:', `data:image/webp;base64,${tiny.toString('base64')}`);
```

Prefer the framework's or host's image pipeline when there is one (below, or an image CDN such as Cloudinary, imgix, Cloudflare Images, Vercel). It does all of this per request and caches it.

## Next.js: `next/image`

```tsx
import Image from 'next/image';
import hero from '@/public/hero.jpg';          // static import: width, height and blurDataURL are automatic

export function Hero() {
  return (
    <Image
      src={hero}
      alt="Team working in the studio"
      priority                                    // eager + high fetch priority; newer Next versions call this `preload`
      placeholder="blur"
      sizes="100vw"
      style={{ width: '100%', height: 'auto' }}
    />
  );
}
```

- Check the installed Next version: `priority` was deprecated in favour of `preload` in newer releases. Use whichever the installed version documents.
- Other images: omit `priority`; they lazy-load by default. Always pass `sizes` when the image isn't a fixed pixel width, or Next serves needlessly large files.
- Remote images need `width`/`height` (or `fill` plus a sized parent) and a `blurDataURL` you generate (for example with `plaiceholder` on the server, or store a ThumbHash with the record).
- Turn on AVIF (Next serves WebP by default):

```js
// next.config.js
module.exports = {
  images: { formats: ['image/avif', 'image/webp'] },
};
```

## Nuxt: `@nuxt/image`

```vue
<NuxtPicture src="/hero.jpg" format="avif,webp" sizes="100vw sm:100vw md:100vw"
             width="1920" height="1080" :img-attrs="{ fetchpriority: 'high', alt: 'Team at work' }"
             preload />
<NuxtImg src="/card.jpg" format="webp" sizes="100vw md:50vw" width="800" height="600"
         loading="lazy" placeholder alt="…" />
```

## Astro

```astro
---
import { Picture } from 'astro:assets';
import hero from '../assets/hero.jpg';
---
<Picture src={hero} formats={['avif', 'webp']} widths={[640, 1280, 1920]} sizes="100vw"
         alt="Team at work" loading="eager" fetchpriority="high" />
```

## SvelteKit

`@sveltejs/enhanced-img`: `<enhanced:img src="./hero.jpg" sizes="100vw" alt="…" fetchpriority="high" />` generates AVIF/WebP and dimensions at build time.

## React without a framework image component

Wrap the pattern once:

```jsx
function SmartImage({ src, srcSet, sizes, width, height, alt, placeholder, priority = false }) {
  const [loaded, setLoaded] = useState(false);
  return (
    <div style={{ aspectRatio: `${width} / ${height}`, background: placeholder ? `center / cover url(${placeholder})` : '#e8e8ec' }}>
      <img
        src={src} srcSet={srcSet} sizes={sizes} width={width} height={height} alt={alt}
        loading={priority ? 'eager' : 'lazy'} fetchPriority={priority ? 'high' : 'auto'} decoding="async"
        onLoad={() => setLoaded(true)}
        style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: loaded || priority ? 1 : 0, transition: 'opacity .3s' }}
      />
    </div>
  );
}
```

(`fetchPriority` is camelCase in React 19; older React versions warn and need `fetchpriority` lowercase.)

## Check it

- DevTools → Network, filter Img, device toolbar at 390 px wide: the hero request should be the small AVIF/WebP, tens of KB, not the original.
- Lighthouse: "Properly size images", "Serve images in next-gen formats" and "Image elements have explicit width and height" should pass; LCP should not be marked as lazily loaded.
- Throttle to "Slow 4G": every image box shows its placeholder at once, and the page never shifts as images arrive.
