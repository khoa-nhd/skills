import { useState } from 'react';
import { toggleLike } from './api.js';

export default function PostCard({ post }) {
  const [liked, setLiked] = useState(post.liked);
  const [likes, setLikes] = useState(post.likes);
  const [pending, setPending] = useState(false);

  async function handleLike() {
    setPending(true);
    try {
      const result = await toggleLike(post.id);
      setLiked(result.liked);
      setLikes(result.likes);
    } catch (err) {
      alert('Something went wrong');
    } finally {
      setPending(false);
    }
  }

  return (
    <article className="post">
      <header className="post__head">
        <img className="post__avatar" src={post.author.avatarUrl} alt="" />
        <div>
          <strong>{post.author.name}</strong>
          <time>{new Date(post.createdAt).toLocaleDateString()}</time>
        </div>
      </header>
      <p className="post__text">{post.text}</p>
      {post.imageUrl && <img className="post__image" src={post.imageUrl} alt="" />}
      <footer className="post__actions">
        <button className={liked ? 'like like--on' : 'like'} disabled={pending} onClick={handleLike}>
          {liked ? '♥' : '♡'} {likes}
        </button>
      </footer>
    </article>
  );
}
