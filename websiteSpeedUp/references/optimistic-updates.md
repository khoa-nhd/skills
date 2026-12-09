# Optimistic updates

When someone taps Like or Send, change the screen at once and talk to the server in the background. The request takes as long as it took before; the user just doesn't wait for it.

## The pattern

1. **Snapshot** the state you are about to change.
2. **Apply** the expected result to the screen immediately.
3. **Send** the request.
4. **On success**, reconcile with what the server returned (real ids, real counts).
5. **On failure**, restore the snapshot *and say so in words* ("Couldn't save your like. Try again."). A silent rollback looks like a bug.

## When to use it, and when not

Use it when the action almost always succeeds and is easy to undo: like, follow, bookmark, star, vote, mark as read, reorder, rename, toggle a setting, send a chat message, add a comment, check a todo, archive (with an Undo toast).

Don't use it when the server decides the result or failure is costly: payments, checkout, placing orders, booking a seat or slot, anything with stock or availability, transfers, irreversible deletes of shared data, or forms with server validation likely to fail. For those, acknowledge the press instantly (pressed state, a button that switches to "Paying…", a progress bar) and show the real result when it arrives.

## Rapid repeats and out-of-order responses

A user who taps Like five times fast sends five requests that can arrive in any order. Two habits keep the final state right:

- **Send the desired state, not "toggle".** `PUT /posts/42/like` with `{ liked: true }` (or PUT vs DELETE) is idempotent: replaying or reordering requests can't flip the state the wrong way.
- **Only the latest intent may touch the screen.** Keep a per-item sequence number. A response or failure that is not for the latest request is ignored, because a newer request already owns the screen.

For created items (messages, comments), generate a client id (`crypto.randomUUID()`) and send it with the request. The server can use it as an idempotency key so a retry never creates a duplicate, and the client uses it to swap the temporary item for the saved one.

## Vanilla JS: a like button

```js
const likeSeq = new Map(); // postId -> latest request number

async function setLiked(postId, liked, ui) {
  const before = ui.read();                       // { liked, count }
  ui.render({ liked, count: before.count + (liked === before.liked ? 0 : liked ? 1 : -1) });

  const seq = (likeSeq.get(postId) ?? 0) + 1;
  likeSeq.set(postId, seq);
  try {
    const res = await fetch(`/api/posts/${postId}/like`, { method: liked ? 'PUT' : 'DELETE' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const saved = await res.json();               // { liked, count } from the server
    if (likeSeq.get(postId) === seq) ui.render(saved);
  } catch {
    if (likeSeq.get(postId) === seq) {
      ui.render(before);
      showToast("Couldn't save your like. Try again.");
    }
  }
}

likeButton.addEventListener('click', () => setLiked(post.id, !ui.read().liked, ui));
```

Note that `before` is the state the user saw at the moment of this tap, so a rollback goes back exactly one step.

## Vanilla JS: sending a message

```js
async function sendMessage(text) {
  const clientId = crypto.randomUUID();
  const msg = { clientId, text, author: me, status: 'sending', createdAt: Date.now() };
  messages.push(msg);
  renderMessages();                                // shows it at once, slightly dimmed
  input.value = '';

  try {
    const res = await fetch('/api/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': clientId },
      body: JSON.stringify({ clientId, text }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    Object.assign(msg, await res.json(), { status: 'sent' });
  } catch {
    msg.status = 'failed';                         // stays in the list with a "Retry" button
  }
  renderMessages();
}
```

Never throw away what the user typed when a send fails: keep the message in the list marked "Not sent · Retry".

## React 19: `useOptimistic`

```jsx
import { useOptimistic, startTransition } from 'react';

function LikeButton({ post, onSaved }) {
  const [optimistic, setOptimistic] = useOptimistic(
    { liked: post.liked, count: post.likes },
    (_current, next) => next,
  );

  function toggle() {
    const liked = !optimistic.liked;
    startTransition(async () => {
      setOptimistic({ liked, count: optimistic.count + (liked ? 1 : -1) });
      try {
        const saved = await api.setLike(post.id, liked);   // sends desired state
        onSaved(saved);                                    // updates the real state
      } catch {
        toast.error("Couldn't save your like.");            // optimistic value reverts on its own
      }
    });
  }

  return (
    <button aria-pressed={optimistic.liked} onClick={toggle}>
      ♥ {optimistic.count}
    </button>
  );
}
```

`useOptimistic` shows the optimistic value only while the transition runs, then falls back to the real state, so the real state must be updated on success (`onSaved`), or the like disappears when the transition ends.

## TanStack Query (v5)

```js
const queryClient = useQueryClient();

const likeMutation = useMutation({
  mutationFn: ({ id, liked }) => api.setLike(id, liked),
  onMutate: async ({ id, liked }) => {
    await queryClient.cancelQueries({ queryKey: ['post', id] });      // stop a refetch overwriting us
    const previous = queryClient.getQueryData(['post', id]);
    queryClient.setQueryData(['post', id], (p) => ({
      ...p, liked, likes: p.likes + (liked ? 1 : -1),
    }));
    return { previous };
  },
  onError: (_err, { id }, context) => {
    queryClient.setQueryData(['post', id], context.previous);
    toast.error("Couldn't save your like.");
  },
  onSettled: (_data, _err, { id }) => queryClient.invalidateQueries({ queryKey: ['post', id] }),
});
```

If the post also lives inside a list query (`['feed']`), update it there too with `setQueryData(['feed'], (posts) => posts.map(...))`, and snapshot both.

Lighter variant: render `mutation.variables` while `mutation.isPending` (for example, a pending comment in the list) and skip the cache surgery.

## SWR

```js
const { data: post, mutate } = useSWR(`/api/posts/${id}`, fetcher);

async function toggleLike() {
  const liked = !post.liked;
  try {
    await mutate(api.setLike(id, liked), {          // resolves to the saved post
      optimisticData: { ...post, liked, likes: post.likes + (liked ? 1 : -1) },
      rollbackOnError: true,
      populateCache: true,
      revalidate: false,
    });
  } catch {
    toast.error("Couldn't save your like.");
  }
}
```

## Redux Toolkit / RTK Query

RTK Query documents this as `onQueryStarted` with `api.util.updateQueryData(...)`, which returns a patch whose `.undo()` you call when `queryFulfilled` rejects.

## Check it

- DevTools → Network → "Slow 3G": the like count changes on the press, not seconds later.
- Block the endpoint (right-click the request → Block request URL) and tap again: the state rolls back and a message explains why.
- Tap Like ten times quickly with throttling on: the final state on screen matches the server after a reload.
