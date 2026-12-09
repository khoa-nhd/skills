# Prefetch on hover or touch start

On a desktop, 200–300 ms usually pass between the pointer settling on a link and the click. On a phone, around 100 ms pass between the finger touching and the tap registering. Start loading the next page in that gap and it is often ready when the click lands.

## What to prefetch

- The next route's **code** (the JS chunk) and its **data** (the GET the next screen will make), or the next **HTML document** on a multi-page site.
- Only same-origin GETs with no side effects. Never logout, delete, "mark as read", add-to-cart or unsubscribe links, or anything that changes state when fetched.
- Not everything on screen. Viewport prefetching of every link burns mobile data; hover/touch intent is the better default, with viewport prefetch only for the one or two most likely next pages.
- Skip it entirely when `navigator.connection?.saveData` is true or `effectiveType` is `2g`/`slow-2g`.

## Framework switches

| Stack | How |
|---|---|
| Next.js | `<Link>` prefetches routes as they enter the viewport in production. To prefetch on intent instead (large link lists, heavy pages): `prefetch={false}` plus `onMouseEnter` / `onTouchStart` → `router.prefetch(href)`. Prefetch the data too, below. |
| React Router v6.4+ / Remix | `<Link prefetch="intent">` (hover and focus). |
| SvelteKit | `data-sveltekit-preload-data="hover"` on `<body>` (the default template has it) also preloads data; `"tap"` for touch-start only. |
| Nuxt | `<NuxtLink>` prefetches in viewport by default; recent versions accept `prefetch-on="interaction"` (check the installed version's docs). |
| Astro | `prefetch: { prefetchAll: true, defaultStrategy: 'hover' }` in `astro.config`. |
| Vue Router / plain SPA | Call the route's lazy `import()` on hover (below). |
| Plain multi-page site | Speculation Rules (below), plus a small fallback script. |

## Prefetching data along with the route (React + TanStack Query)

```jsx
function PostLink({ id, children }) {
  const router = useRouter();               // next/navigation
  const queryClient = useQueryClient();
  const warm = () => {
    router.prefetch(`/posts/${id}`);
    queryClient.prefetchQuery({ queryKey: ['post', id], queryFn: () => getPost(id), staleTime: 30_000 });
  };
  return (
    <Link href={`/posts/${id}`} prefetch={false} onMouseEnter={warm} onTouchStart={warm} onFocus={warm}>
      {children}
    </Link>
  );
}
```

`prefetchQuery` does nothing if fresh data is already cached, so calling it on every hover is cheap. With SWR: `preload(key, fetcher)`.

## Lazy route chunks in a plain SPA

```js
const routes = {
  '/settings': () => import('./pages/Settings.js'),
  '/reports':  () => import('./pages/Reports.js'),
};
// The browser caches the module after the first import(), so calling it on hover warms it for the click.
link.addEventListener('pointerenter', () => routes[link.pathname]?.(), { once: true });
```

## Multi-page sites: Speculation Rules (Chromium)

```html
<script type="speculationrules">
{
  "prefetch": [{
    "where": {
      "and": [
        { "href_matches": "/*" },
        { "not": { "href_matches": "/logout" } },
        { "not": { "href_matches": "/cart/*" } },
        { "not": { "selector_matches": "[data-no-prefetch], [rel~=nofollow]" } }
      ]
    },
    "eagerness": "moderate"
  }]
}
</script>
```

`"moderate"` prefetches after about 200 ms of hover, or on pointerdown/touch. `"prerender"` instead of `"prefetch"` renders the whole page in the background for near-instant navigation, but runs its scripts and analytics, so check with the user before using it.

## Fallback script for other browsers (and any site)

```js
(() => {
  const conn = navigator.connection;
  if (conn && (conn.saveData || /2g/.test(conn.effectiveType))) return;
  if (HTMLScriptElement.supports?.('speculationrules')) return;   // speculation rules already cover it

  const done = new Set();
  const canPrefetch = document.createElement('link').relList.supports?.('prefetch');

  function prefetch(a) {
    if (!a || a.origin !== location.origin || a.hasAttribute('data-no-prefetch')) return;
    if (a.target === '_blank' || a.hasAttribute('download')) return;
    const url = a.href.split('#')[0];
    if (done.has(url) || url === location.href.split('#')[0]) return;
    done.add(url);
    if (canPrefetch) {
      const link = document.createElement('link');
      link.rel = 'prefetch';
      link.href = url;
      document.head.append(link);
    } else {
      fetch(url, { credentials: 'include', priority: 'low' }).catch(() => {});   // Safari: warms the HTTP cache if cacheable
    }
  }

  let hoverTimer;
  document.addEventListener('mouseover', (e) => {
    const a = e.target.closest?.('a[href]');
    clearTimeout(hoverTimer);
    if (a) hoverTimer = setTimeout(() => prefetch(a), 65);   // ignores links the pointer only passes over
  });
  document.addEventListener('mouseout', () => clearTimeout(hoverTimer));
  document.addEventListener('touchstart', (e) => prefetch(e.target.closest?.('a[href]')), { passive: true });
})();
```

The fetch fallback only helps when the server sends cacheable headers for the page. If pages are `no-store`, prefetch the data the page needs instead, or leave Safari out.

## Check it

DevTools → Network, hover a link without clicking: a request for the next page (or its chunk and data) should start, marked as prefetch or low priority. Click: the navigation should use it (served from prefetch cache, or a much shorter request). Hover a logout link: nothing should be requested.
