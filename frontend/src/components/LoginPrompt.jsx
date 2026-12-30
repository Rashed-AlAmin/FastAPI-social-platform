import { useContext, useEffect, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';

const buttonStyle = {
  width: '100%',
  padding: '12px',
  marginBottom: '10px',
  fontSize: '15px',
  fontWeight: '600',
  border: 'none',
  borderRadius: '8px',
  cursor: 'pointer'
};

export default function LoginPrompt() {
  const { loginPromptOpen, closeLoginPrompt } = useContext(AuthContext);
  const dialog = useRef(null);
  const navigate = useNavigate();
  const { pathname } = useLocation();

  useEffect(() => {
    if (loginPromptOpen) dialog.current.showModal();
    else dialog.current.close();
  }, [loginPromptOpen]);

  // Remember the page, so the person comes back to it after logging in.
  const goTo = (path) => {
    closeLoginPrompt();
    navigate(path, { state: { from: pathname } });
  };

  return (
    <dialog
      ref={dialog}
      onClose={closeLoginPrompt}
      aria-labelledby="login-prompt-title"
      style={{
        width: '340px',
        margin: 'auto',
        padding: '28px',
        border: 'none',
        borderRadius: '12px',
        textAlign: 'center',
        boxShadow: '0 8px 24px rgba(0,0,0,0.25)'
      }}
    >
      <h2 id="login-prompt-title" style={{ margin: '0 0 8px 0', fontSize: '20px', color: '#1f2937' }}>
        Log in to SocialHub
      </h2>
      <p style={{ margin: '0 0 20px 0', fontSize: '14px', color: '#6b7280' }}>
        You need an account to like, comment and post.
      </p>
      <button onClick={() => goTo('/login')} style={{ ...buttonStyle, color: 'white', background: '#3b82f6' }}>
        Log in
      </button>
      <button onClick={() => goTo('/register')} style={{ ...buttonStyle, color: '#3b82f6', background: '#eff6ff' }}>
        Create new account
      </button>
      <button onClick={closeLoginPrompt} style={{ ...buttonStyle, marginBottom: 0, color: '#6b7280', background: 'transparent' }}>
        Not now
      </button>
    </dialog>
  );
}
