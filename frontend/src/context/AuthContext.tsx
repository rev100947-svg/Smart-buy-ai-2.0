import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiFetch, getToken, setToken } from '../services/api';
import { AIModeSlug, applyDocumentDirection, detectInitialLanguage, Language } from '../utils/i18n';

interface UserInfo {
  id: number;
  email: string;
  full_name: string;
  role: string;
  preferred_language: Language;
  profile?: any;
}

interface AuthContextValue {
  user: UserInfo | null;
  loading: boolean;
  language: Language;
  setLanguage: (lang: Language) => void;
  aiMode: AIModeSlug;
  setAiMode: (mode: AIModeSlug) => void;
  voiceOpen: boolean;
  setVoiceOpen: (open: boolean) => void;
  activeProductId: number | null;
  setActiveProductId: (id: number | null) => void;
  unreadNotifications: number;
  refreshNotificationsCount: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, full_name: string, password: string, lang: Language) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [language, setLanguageState] = useState<Language>(() => detectInitialLanguage());
  const [aiMode, setAiModeState] = useState<AIModeSlug>(
    () => (localStorage.getItem('smartbuy_ai_mode') as AIModeSlug) || 'quick'
  );
  const [voiceOpen, setVoiceOpen] = useState(false);
  const [activeProductId, setActiveProductId] = useState<number | null>(null);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  useEffect(() => {
    applyDocumentDirection(language);
  }, [language]);

  const setLanguage = (lang: Language) => {
    setLanguageState(lang);
    localStorage.setItem('smartbuy_lang', lang);
    applyDocumentDirection(lang);
    if (getToken()) {
      apiFetch('/users/profile', {
        method: 'PUT',
        body: JSON.stringify({ preferred_language: lang }),
      }).catch(() => {});
    }
  };

  const setAiMode = (mode: AIModeSlug) => {
    setAiModeState(mode);
    localStorage.setItem('smartbuy_ai_mode', mode);
    if (getToken()) {
      apiFetch('/users/profile', {
        method: 'PUT',
        body: JSON.stringify({ default_ai_mode: mode }),
      }).catch(() => {});
    }
  };

  const refreshNotificationsCount = async () => {
    if (!getToken()) {
      setUnreadNotifications(0);
      return;
    }
    try {
      const r = await apiFetch<{ notifications: { is_read: boolean }[] }>('/notifications');
      setUnreadNotifications(r.notifications.filter((n) => !n.is_read).length);
    } catch {
      setUnreadNotifications(0);
    }
  };

  const refreshUser = async () => {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const u = await apiFetch<UserInfo>('/auth/me');
      setUser(u);
      if (u.preferred_language && !localStorage.getItem('smartbuy_lang')) {
        setLanguageState(u.preferred_language);
      }
      if (u.profile?.default_ai_mode) {
        setAiModeState(u.profile.default_ai_mode as AIModeSlug);
      }
      await refreshNotificationsCount();
    } catch {
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: UserInfo }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setToken(res.access_token);
    setUser(res.user);
    await refreshNotificationsCount();
  };

  const register = async (email: string, full_name: string, password: string, lang: Language) => {
    const res = await apiFetch<{ access_token: string; user: UserInfo }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, full_name, password, preferred_language: lang }),
    });
    setToken(res.access_token);
    setUser(res.user);
    setLanguage(lang);
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setUnreadNotifications(0);
    apiFetch('/auth/logout', { method: 'POST' }).catch(() => {});
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        language,
        setLanguage,
        aiMode,
        setAiMode,
        voiceOpen,
        setVoiceOpen,
        activeProductId,
        setActiveProductId,
        unreadNotifications,
        refreshNotificationsCount,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
