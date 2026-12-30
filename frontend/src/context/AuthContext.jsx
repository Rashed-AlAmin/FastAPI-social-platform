import { createContext, useState, useEffect } from 'react';
import { authAPI } from '../services/api';
import api from '../services/api';

export const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loginPromptOpen, setLoginPromptOpen] = useState(false);

  // While a saved login is still being checked, the person is not a guest yet.
  const isGuest = !loading && !user;

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      fetchUserInfo(token);
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUserInfo = async (token) => {
    try {
      const response = await api.get('/me');
      setUser({ ...response.data, token });
    } catch (err) {
      console.error('Failed to fetch user info');
      localStorage.removeItem('token');
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    const response = await authAPI.login(email, password);
    const token = response.data.access_token;
    localStorage.setItem('token', token);
    await fetchUserInfo(token);
    return response;
  };

  const register = async (email, username, password) => {
    const response = await authAPI.register(email, username, password);
    return response;
  };

  const logout = () => {
    localStorage.removeItem('token');
    setUser(null);
  };

  const askToLogin = () => setLoginPromptOpen(true);
  const closeLoginPrompt = () => setLoginPromptOpen(false);

  // Logins expire after a while. Returns true if that is why a request failed.
  const handleExpiredLogin = (err) => {
    if (err.response?.status !== 401) return false;
    logout();
    askToLogin();
    return true;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isGuest,
        login,
        register,
        logout,
        loading,
        loginPromptOpen,
        askToLogin,
        closeLoginPrompt,
        handleExpiredLogin
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};