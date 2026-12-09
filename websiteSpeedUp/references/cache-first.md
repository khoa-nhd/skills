# Cache first, refresh behind the scenes

Open on what the user saw last time, then fetch fresh data quietly and update in place. This is stale-while-revalidate: a cached screen in 0 ms beats a skeleton in 0 ms beats a spinner for 2 s.

## Layers, from cheapest to most durable

| Layer | Survives | Use for |
|---|---|---|
| In-memory query cache | Navigating inside the SPA | Going back to a list, switching tabs |
| `localStorage` / IndexedDB | Reloads, closing the app | The first screen on the next visit |
| HTTP `Cache-Control: max-age=0, stale-while-revalidate=…` | Reloads (browser cache) | API GETs and pages the server can mark |
| Service worker, stale-while-revalidate strategy | Reloads, offline | App shell, static assets, key API GETs |

Most apps get the biggest win from the first two.

## Rules

- **Scope the cache to the user.** Put the user id in the cache key and wipe the cache on logout, so a shared computer never shows the last person's inbox.
- **Store only what is on screen.** Never tokens, never secrets. `localStorage` is readable by any script on the origin.
- **Version the cache.** Put a schema version in the key; when the shape of the data changes, bump it so old entries are ignored instead of crashing the render.
- **Update without jumping.** When fresh data differs, update in place. For feeds where new items arrive at the top, keep the scroll position and show a "3 new posts" pill rather than shoving content down under the user's finger.
- **Say when it matters.** For prices, stock, balances or anything time-sensitive, show a quiet "Updating…" or "Updated 2 min ago" while the refresh runs.
- **Errors keep the cache.** If the refresh fails and cached data is on screen, keep showing it with a small "Couldn't refresh" notice, rather than replacing it with an error page.

## TanStack Query

The in-memory part is built in: a query with cached data renders it immediately and refetches in the background when it is stale.

```js
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,          // fresh for 30 s: no refetch at all inside that window
      gcTime: 24 * 60 * 60_000,   // keep unused data a day (must be ≥ persister maxAge)
    },
  },
});
```

Persist it across reloads:

```js
import { persistQueryClient } from '@tanstack/react-query-persist-client';
import { createSyncStoragePersister } from '@tanstack/query-sync-storage-persister';

persistQueryClient({
  queryClient,
  persister: createSyncStoragePersister({ storage: window.localStorage, key: `rq-cache:v1:${userId}` }),
  maxAge: 24 * 60 * 60_000,
});
```

(Or `<PersistQueryClientProvider>` in React. For large caches, use `createAsyncStoragePersister` with an IndexedDB store such as `idb-keyval`.) On logout: `queryClient.clear()` and remove the storage key.

For filters and pagination, `placeholderData: keepPreviousData` keeps the previous page on screen while the next one loads, instead of flashing back to a skeleton.

## SWR

SWR is stale-while-revalidate by name: cached data renders first, revalidation happens on mount, focus and reconnect. To persist across reloads, give it a cache provider backed by `localStorage`:

```js
function localStorageProvider() {
  const key = `swr-cache:v1:${currentUserId()}`;
  const map = new Map(JSON.parse(localStorage.getItem(key) || '[]'));
  window.addEventListener('beforeunload', () => {
    try { localStorage.setItem(key, JSON.stringify([...map.entries()])); } catch { /* quota */ }
  });
  return map;
}

<SWRConfig value={{ provider: localStorageProvider }}>
  <App />
</SWRConfig>
```

## Vanilla JS

```js
const CACHE_VERSION = 1;

export async function cacheFirst(key, fetcher, render, { userId = 'anon' } = {}) {
  const storageKey = `swr:v${CACHE_VERSION}:${userId}:${key}`;
  let shownCached = false;

  try {
    const cached = JSON.parse(localStorage.getItem(storageKey));
    if (cached) { render(cached.data, { stale: true, savedAt: cached.savedAt }); shownCached = true; }
  } catch { /* corrupt entry: ignore it */ }

  try {
    const fresh = await fetcher();
    render(fresh, { stale: false });
    try {
      localStorage.setItem(storageKey, JSON.stringify({ data: fresh, savedAt: Date.now() }));
    } catch { /* storage full or disabled: the app still works */ }
  } catch (err) {
    if (!shownCached) throw err;   // nothing on screen: let the caller show its error state
    showNotice("Couldn't refresh. Showing your last saved view.");
  }
}

export function clearUserCache(userId) {
  for (const k of Object.keys(localStorage)) {
    if (k.startsWith('swr:') && k.includes(`:${userId}:`)) localStorage.removeItem(k);
  }
}
```

Usage: `cacheFirst('feed', () => fetch('/api/feed').then(r => r.json()), renderFeed, { userId })`. The render function must cope with being called twice (cached, then fresh) without duplicating items: replace, don't append.

## Next.js

- App Router keeps visited route segments in its client router cache, so back/forward is instant by default.
- For client-fetched data, use SWR or TanStack Query as above.
- For server-fetched data, set revalidation with `fetch(url, { next: { revalidate: 60 } })` or route-level `export const revalidate = 60`, so most requests get a cached page while it regenerates in the background.

## Service worker (Workbox)

```js
import { registerRoute } from 'workbox-routing';
import { StaleWhileRevalidate } from 'workbox-strategies';
import { ExpirationPlugin } from 'workbox-expiration';

registerRoute(
  ({ url, request }) => request.method === 'GET' && url.pathname.startsWith('/api/feed'),
  new StaleWhileRevalidate({
    cacheName: 'api-feed',
    plugins: [new ExpirationPlugin({ maxEntries: 50, maxAgeSeconds: 24 * 60 * 60 })],
  }),
);
```

Only for GETs whose responses are the same for everyone, or clear the cache on logout (`caches.delete('api-feed')`). Service workers are a bigger commitment (update flow, debugging); suggest one to the user rather than adding it quietly.

## Check it

Load the screen, reload with "Slow 4G": the previous content appears at once and then updates. Log out and in as another user: none of the first user's data appears.
