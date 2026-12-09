const BASE = '/api';

export async function getPosts() {
  const res = await fetch(`${BASE}/posts?limit=2000`);
  if (!res.ok) throw new Error('Failed to load posts');
  return res.json(); // [{ id, author: { name, avatarUrl }, text, imageUrl, likes, liked, createdAt }]
}

// Toggles the like on the server and returns { liked, likes }
export async function toggleLike(postId) {
  const res = await fetch(`${BASE}/posts/${postId}/like/toggle`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to like');
  return res.json();
}
