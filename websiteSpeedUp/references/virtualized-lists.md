# Virtualized long lists

Rendering 2,000 rows creates 2,000 sets of DOM nodes, images and listeners, and every scroll, hover and state change pays for all of them. A virtualized list renders only the rows in view plus a few on each side, and moves them as you scroll. A thousand rows then cost about as much as ten.

## Pick the lightest tool that works

| List | Use |
|---|---|
| Under ~100 simple rows | Nothing. Render it. |
| Hundreds to a few thousand rows of mostly static content | CSS `content-visibility: auto` on each row. Zero JavaScript, keeps Ctrl+F, anchor links and screen readers working. |
| Thousands of rows, heavy rows, or scroll that still janks | Real virtualization (a library below). |
| Unbounded feed (infinite scroll) | Virtualization plus page-by-page loading. |

### `content-visibility` first

```css
.row {
  content-visibility: auto;
  contain-intrinsic-size: auto 96px;   /* estimated row height; "auto" remembers the real one once rendered */
}
```

The browser skips layout and paint for off-screen rows but they stay in the DOM. It doesn't reduce DOM size or memory, so very large lists still need real virtualization.

## Rules for real virtualization

- **Stable keys**: the item's id, never the index, or rows remount and lose state while scrolling.
- **Know or measure heights.** Fixed heights are simplest. For varying heights, give a good estimate and let the library measure each rendered row.
- **Overscan** a few rows (5–10) so fast scrolling doesn't show blank space.
- **Keep rows cheap**: memoize row components and avoid creating new props objects on every render.
- **Restore scroll position** when the user comes back to the list (store the offset or the first visible index).
- **Accessibility**: off-screen rows don't exist, so give the container `role="list"` and each row `role="listitem"` with `aria-setsize` (total) and `aria-posinset` (index + 1). Keep keyboard focus working; if a focused row scrolls out of the window, it unmounts.
- **Ctrl+F won't find rows that aren't rendered.** If finding text in the list matters, provide a search box, or use `content-visibility` instead.
- **Images in rows** need fixed dimensions (see images.md), or measured heights change as they load and the list jumps.

## React: TanStack Virtual

```jsx
import { useRef } from 'react';
import { useVirtualizer } from '@tanstack/react-virtual';

function PostList({ posts }) {
  const parentRef = useRef(null);
  const virtualizer = useVirtualizer({
    count: posts.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 120,
    overscan: 6,
    getItemKey: (index) => posts[index].id,
  });

  return (
    <div ref={parentRef} style={{ height: '100dvh', overflowY: 'auto' }}>
      <div role="list" style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
        {virtualizer.getVirtualItems().map((row) => (
          <div
            key={row.key}
            role="listitem"
            aria-setsize={posts.length}
            aria-posinset={row.index + 1}
            data-index={row.index}
            ref={virtualizer.measureElement}          /* measures varying heights */
            style={{ position: 'absolute', top: 0, left: 0, width: '100%', transform: `translateY(${row.start}px)` }}
          >
            <PostCard post={posts[row.index]} />
          </div>
        ))}
      </div>
    </div>
  );
}
```

When the whole page scrolls (no inner scroll box), use `useWindowVirtualizer` with `scrollMargin` set to the list's offset from the top of the page.

Infinite loading: when the last virtual item's index is near `posts.length - 1`, call `fetchNextPage()` (TanStack Query's `useInfiniteQuery`).

Other good options: `react-virtuoso` (handles varying heights, chat-style reversed lists and grouping out of the box), `react-window` (small, fixed-size lists).

## Vue

`@tanstack/vue-virtual` (`useVirtualizer` with the same options, returns a ref), or `vue-virtual-scroller` (`<RecycleScroller>` for fixed heights, `<DynamicScroller>` for varying).

## Svelte

`@tanstack/svelte-virtual`, or `svelte-virtual-list`.

## Plain JS, fixed row height

```js
function virtualList(container, items, rowHeight, renderRow, overscan = 6) {
  const spacer = document.createElement('div');
  spacer.style.cssText = `position:relative;height:${items.length * rowHeight}px`;
  container.style.overflowY = 'auto';
  container.replaceChildren(spacer);

  let frame = 0;
  function paint() {
    frame = 0;
    const first = Math.max(0, Math.floor(container.scrollTop / rowHeight) - overscan);
    const last = Math.min(items.length, Math.ceil((container.scrollTop + container.clientHeight) / rowHeight) + overscan);
    const rows = [];
    for (let i = first; i < last; i++) {
      const row = renderRow(items[i], i);
      row.style.cssText += `;position:absolute;left:0;right:0;height:${rowHeight}px;transform:translateY(${i * rowHeight}px)`;
      rows.push(row);
    }
    spacer.replaceChildren(...rows);
  }
  container.addEventListener('scroll', () => { frame ||= requestAnimationFrame(paint); }, { passive: true });
  paint();
}
```

For anything beyond fixed heights, prefer a library.

## Check it

DevTools → Elements: the list container should hold a few dozen row nodes, not thousands. Performance panel with CPU 4x slowdown: scrolling should stay at or near 60 fps with no long tasks.
