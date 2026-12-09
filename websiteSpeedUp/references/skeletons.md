# Skeleton loaders instead of spinners

A spinner says "wait". A skeleton says "here is what is coming": the eye starts reading the layout (where the title goes, where the image goes) before the data arrives, so the wait feels shorter and the content doesn't jolt into place when it lands.

## Rules

- **Mirror the real component.** Same outer wrappers, paddings, gaps, image boxes and line heights as the loaded state. The best skeleton reuses the real component's layout classes. If the loaded card is 112 px tall, the skeleton card is 112 px tall; any difference becomes a layout shift.
- **Show a realistic count.** As many items as fill the viewport (often 4–8 cards, or the page size if it is small). One lonely skeleton row in a list of 20 still jumps.
- **First load only.** When data is already on screen and is being refreshed (refetch, filter change, pagination), keep the old data visible: dim it slightly or add a thin progress bar. Swapping real content back to a skeleton feels slower than doing nothing.
- **Region by region.** Each part of the page that loads separately gets its own skeleton, so the header and nav render immediately and only the feed area waits. Don't block the whole page on the slowest request.
- **Calm motion.** A gentle shimmer (1.2–1.6 s cycle) or a soft pulse. Stop it under `prefers-reduced-motion`.
- **Tell assistive tech.** `aria-busy="true"` on the loading region and a visually hidden "Loading posts…" text. Hide the decorative skeleton shapes with `aria-hidden="true"`.
- **Inline progress inside a button is fine.** This rule is about content areas. A small spinner inside a "Pay" button that can't be optimistic is still appropriate.

## CSS (any stack)

```css
.skeleton {
  --sk-base: #e8e8ec;
  --sk-shine: #f4f4f6;
  background: linear-gradient(90deg, var(--sk-base) 25%, var(--sk-shine) 37%, var(--sk-base) 63%);
  background-size: 400% 100%;
  animation: skeleton-shimmer 1.4s ease infinite;
  border-radius: 6px;
}
@media (prefers-color-scheme: dark) {
  .skeleton { --sk-base: #26262b; --sk-shine: #303036; }
}
@keyframes skeleton-shimmer {
  from { background-position: 100% 50%; }
  to   { background-position: 0 50%; }
}
@media (prefers-reduced-motion: reduce) {
  .skeleton { animation: none; }
}
.skeleton-text { height: 0.9em; margin: 0.35em 0; }   /* one line of body text */
.skeleton-circle { border-radius: 50%; }
.visually-hidden {
  position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap;
}
```

If the project uses Tailwind: `animate-pulse rounded-md bg-neutral-200 dark:bg-neutral-800` with the real component's sizing classes does the same job. With shadcn/ui, use its `<Skeleton>`.

## React

Build the skeleton from the same layout as the card it stands in for:

```jsx
function PostCard({ post }) {
  return (
    <article className="post-card">
      <header className="post-card__head">
        <img className="avatar" src={post.author.avatar} width="40" height="40" alt="" />
        <span className="post-card__name">{post.author.name}</span>
      </header>
      <p className="post-card__text">{post.text}</p>
      <div className="post-card__media" style={{ aspectRatio: '4 / 3' }}>{/* image */}</div>
    </article>
  );
}

function PostCardSkeleton() {
  return (
    <article className="post-card" aria-hidden="true">
      <header className="post-card__head">
        <div className="skeleton skeleton-circle" style={{ width: 40, height: 40 }} />
        <div className="skeleton skeleton-text" style={{ width: '30%' }} />
      </header>
      <div className="skeleton skeleton-text" style={{ width: '92%' }} />
      <div className="skeleton skeleton-text" style={{ width: '64%' }} />
      <div className="post-card__media skeleton" style={{ aspectRatio: '4 / 3' }} />
    </article>
  );
}

function Feed() {
  const { data: posts, isPending } = usePosts();
  if (isPending) {
    return (
      <section aria-busy="true">
        <span className="visually-hidden">Loading posts…</span>
        {Array.from({ length: 6 }, (_, i) => <PostCardSkeleton key={i} />)}
      </section>
    );
  }
  return <section>{posts.map((p) => <PostCard key={p.id} post={p} />)}</section>;
}
```

With Suspense, the skeleton is the fallback: `<Suspense fallback={<FeedSkeleton />}><Feed /></Suspense>`.

With TanStack Query, use `isPending` (no data yet) for the skeleton, not `isFetching` (which is also true during background refreshes, when the old data should stay).

## Next.js App Router

A `loading.tsx` next to `page.tsx` becomes the Suspense fallback for that route and shows instantly on navigation:

```tsx
// app/feed/loading.tsx
export default function Loading() {
  return <FeedSkeleton />;
}
```

For a slow part of a page, wrap just that server component in `<Suspense fallback={<PartSkeleton />}>` so the rest of the page streams first.

## Vue / Nuxt

```vue
<template>
  <section :aria-busy="pending">
    <template v-if="pending">
      <span class="visually-hidden">Loading posts…</span>
      <PostCardSkeleton v-for="i in 6" :key="i" />
    </template>
    <PostCard v-else v-for="p in posts" :key="p.id" :post="p" />
  </section>
</template>
```

In Nuxt, `useFetch` / `useAsyncData` with `lazy: true` gives you `pending` (`status === 'pending'` in newer versions) without blocking navigation.

## Plain HTML

Ship the skeleton markup in the HTML so it shows before any JavaScript runs, then replace it:

```html
<section id="feed" aria-busy="true">
  <span class="visually-hidden">Loading posts…</span>
  <!-- 6 × skeleton card markup -->
</section>
```

```js
const feed = document.getElementById('feed');
const posts = await loadPosts();
feed.replaceChildren(...posts.map(renderPostCard));
feed.removeAttribute('aria-busy');
```

## Check it

DevTools → Network → "Slow 4G", reload. The skeleton should appear with the first paint and the real content should land in the same boxes. In the Performance panel, no layout-shift entries should appear when the content arrives.
