import { useContext, useState } from 'react';
import { postsAPI } from '../services/api';
import { AuthContext } from '../context/AuthContext';

export default function LikeButton({ post }) {
  const [liked, setLiked] = useState(post.liked_by_me);
  const [likes, setLikes] = useState(post.likes);
  const [saving, setSaving] = useState(false);
  const { isGuest, askToLogin, handleExpiredLogin } = useContext(AuthContext);

  const handleClick = async (e) => {
    e.stopPropagation();
    if (isGuest) {
      askToLogin();
      return;
    }

    // Show the change straight away, and undo it if the server says no.
    setLiked(!liked);
    setLikes(liked ? likes - 1 : likes + 1);
    setSaving(true);
    try {
      if (liked) {
        await postsAPI.unlike(post.id);
      } else {
        await postsAPI.like(post.id);
      }
    } catch (err) {
      setLiked(liked);
      setLikes(likes);
      if (!handleExpiredLogin(err)) {
        alert('Could not save your like. Please try again.');
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <button
      onClick={handleClick}
      disabled={saving}
      aria-pressed={liked}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        padding: '6px 12px',
        fontSize: '14px',
        fontWeight: '600',
        color: liked ? '#ef4444' : '#6b7280',
        background: liked ? '#fef2f2' : 'transparent',
        border: 'none',
        borderRadius: '6px',
        cursor: saving ? 'not-allowed' : 'pointer'
      }}
    >
      <span style={{ fontSize: '16px' }}>{liked ? '❤️' : '🤍'}</span>
      <span>{liked ? 'Liked' : 'Like'} · {likes}</span>
    </button>
  );
}
