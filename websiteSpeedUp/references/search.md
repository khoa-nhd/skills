# Debounced search that cancels old requests

Searching on every keystroke sends a request per letter. They race, and a slow answer for "rea" can land after the answer for "react" and overwrite it: the box says one thing, the results another. Debounce to send fewer requests; cancel and guard so the ones that are sent can never land out of order.

## The four parts

1. **Debounce** the network call: wait 150–300 ms after the last keystroke (250 ms is a good default). Typing stays smooth and a word becomes one request, not five.
2. **Abort** the previous request when a new one starts (`AbortController`). It frees the connection and the server's time.
3. **Guard** the result: render only if it still answers the current query. Abort alone is not enough, because a response can finish parsing just before the abort.
4. **Keep the previous results visible** while the next ones load (dimmed, or with a small progress line in the input). Replacing results with a spinner on every keystroke makes the list flicker.

And the details that make it feel right:

- Listen to `input`, not `keyup`: it fires on paste, autocomplete, IME composition end and voice input.
- Trim the query. An empty query clears results and aborts anything in flight, immediately, without waiting for the debounce.
- `encodeURIComponent` the query.
- Cache answers by query in a `Map`. Backspacing to a previous query shows it instantly.
- An `AbortError` is not an error: never show it to the user.
- Show "No results" only after the latest request finished, never while it is still loading.
- If the data is already in memory (filtering a local list), don't debounce. Filter on every keystroke and keep typing responsive with `useDeferredValue` (React) or by filtering in a `requestAnimationFrame`.

## Vanilla JS

```js
const input = document.querySelector('#search');
const resultsEl = document.querySelector('#results');
const cache = new Map();
let timer;
let controller;

input.addEventListener('input', () => {
  clearTimeout(timer);
  const q = input.value.trim();

  if (!q) {
    controller?.abort();
    renderResults([]);
    setLoading(false);
    return;
  }
  if (cache.has(q)) {
    controller?.abort();
    renderResults(cache.get(q));
    setLoading(false);
    return;
  }
  setLoading(true);                       // dims the current results, does not remove them
  timer = setTimeout(() => runSearch(q), 250);
});

async function runSearch(q) {
  controller?.abort();
  controller = new AbortController();
  const { signal } = controller;

  try {
    const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal });
    if (!res.ok) throw new Error(`Search failed (${res.status})`);
    const results = await res.json();
    cache.set(q, results);
    if (q !== input.value.trim()) return; // the user has moved on: this answer is stale
    renderResults(results);
    setLoading(false);
  } catch (err) {
    if (err.name === 'AbortError') return; // replaced by a newer search
    setLoading(false);
    showSearchError("Search isn't responding. Try again.");
  }
}

function setLoading(on) {
  resultsEl.toggleAttribute('aria-busy', on);
  resultsEl.classList.toggle('is-loading', on); // e.g. .is-loading { opacity: .6; transition: opacity .15s }
}
```

Announce result counts politely for screen readers: a `role="status"` element with "12 results".

## React: a hook

```jsx
import { useEffect, useState } from 'react';

function useDebouncedValue(value, delay = 250) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return debounced;
}

export function useSearch(query) {
  const q = useDebouncedValue(query.trim());
  const [state, setState] = useState({ results: [], loading: false, error: null });

  useEffect(() => {
    if (!q) { setState({ results: [], loading: false, error: null }); return; }
    const controller = new AbortController();
    setState((s) => ({ ...s, loading: true, error: null }));        // keeps old results

    fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal: controller.signal })
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((results) => setState({ results, loading: false, error: null }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState((s) => ({ ...s, loading: false, error }));
      });

    return () => controller.abort();   // runs when q changes: the old request can never land
  }, [q]);

  return state;
}
```

The effect's cleanup aborting the request is both the cancel and the guard: once `q` changes, the old effect's `then` never runs because its fetch rejects with `AbortError`.

## TanStack Query

```js
const q = useDebouncedValue(query.trim());
const { data, isFetching, isPending } = useQuery({
  queryKey: ['search', q],
  queryFn: ({ signal }) =>
    fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal }).then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    }),
  enabled: q.length > 0,
  placeholderData: keepPreviousData,   // old results stay while the new ones load
  staleTime: 60_000,                   // backspacing to an earlier query is instant
});
```

Results are keyed by query, so a late answer for an old query lands in its own cache entry and never shows up under the new one. Passing `signal` to `fetch` lets the library cancel requests nobody is waiting for any more.

## Vue

```js
import { ref, watch } from 'vue';

const query = ref('');
const results = ref([]);
const loading = ref(false);
let timer;

watch(query, (value, _old, onCleanup) => {
  const q = value.trim();
  clearTimeout(timer);
  if (!q) { results.value = []; loading.value = false; return; }
  const controller = new AbortController();
  onCleanup(() => { clearTimeout(timer); controller.abort(); });
  loading.value = true;
  timer = setTimeout(async () => {
    try {
      const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal: controller.signal });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      results.value = await res.json();
      loading.value = false;
    } catch (e) {
      if (e.name !== 'AbortError') loading.value = false;
    }
  }, 250);
});
```

## Check it

DevTools → Network → "Slow 3G". Type a long query quickly, then pause: only the last request (or one or two) should complete; earlier ones show as "(canceled)". The results always match the text in the box. Backspace to an earlier query: results appear instantly from the cache.
