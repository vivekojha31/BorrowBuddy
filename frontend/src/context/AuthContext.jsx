import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { fetchCurrentUser, loginStudent, registerStudent } from '../api/authApi';
import { TOKEN_STORAGE_KEY, USER_STORAGE_KEY } from '../api/axios';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem(USER_STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [initializing, setInitializing] = useState(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)));

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const persistSession = useCallback((accessToken, userData) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(userData));
    setToken(accessToken);
    setUser(userData);
  }, []);

  const refreshUser = useCallback(async () => {
    const activeToken = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!activeToken) {
      setInitializing(false);
      return null;
    }
    try {
      const freshUser = await fetchCurrentUser();
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(freshUser));
      setUser(freshUser);
      return freshUser;
    } catch {
      clearSession();
      return null;
    } finally {
      setInitializing(false);
    }
  }, [clearSession]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handleUnauthorized = () => clearSession();
    window.addEventListener('borrowbuddy:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('borrowbuddy:unauthorized', handleUnauthorized);
  }, [clearSession]);

  const login = async (credentials) => {
    const data = await loginStudent(credentials);
    persistSession(data.access_token, data.user);
    return data.user;
  };

  const register = async (payload) => {
    const data = await registerStudent(payload);
    persistSession(data.access_token, data.user);
    return data.user;
  };

  const logout = () => {
    clearSession();
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        initializing,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}
