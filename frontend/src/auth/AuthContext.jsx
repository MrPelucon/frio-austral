import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, login, logout, refresh, clearSession, onSessionExpired, errorMessage,
  sessionGeneration, hasAccessToken, onTokenRefreshed, expireSession } from '../api/client.js';
import { hasAny } from './access.js';
import { createProfileSync } from './profileSync.js';

const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState('');
  const [profileError, setProfileError] = useState('');
  const authenticated = Boolean(user);

  useEffect(() => {
    let active = true;
    const expected = sessionGeneration();
    const controller = new AbortController();
    const unsubscribe = onSessionExpired(() => {
      setUser(null);
      setProfileError('');
      setNotice('La sesión expiró o cambió en otra pestaña. Inicie sesión nuevamente.');
    });
    refresh().then(() => {
      if (!active || expected !== sessionGeneration()) return null;
      return api.get('/api/auth/me/', { signal: controller.signal });
    }).then(response => {
      if (active && response && expected === sessionGeneration()) setUser(response.data);
    }).catch(error => {
      if (!active || expected !== sessionGeneration()) return;
      if (error.response?.status !== 401) setNotice(errorMessage(error));
      clearSession();
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; controller.abort(); unsubscribe(); };
  }, []);

  useEffect(() => {
    if (!authenticated) return;
    const coordinator = createProfileSync({
      generation: sessionGeneration,
      load: async signal => (await api.get('/api/auth/me/', { signal })).data,
      apply: profile => {
        setUser(profile);
        setProfileError('');
      },
      onError: (error, expected) => {
        if (error.response?.status === 401) {
          expireSession(expected);
        } else {
          // Un error transitorio no concede permisos ni elimina la sesión.
          setProfileError('No se pudo actualizar el perfil. ' + errorMessage(error));
        }
      },
    });
    const sync = () => {
      if (hasAccessToken()) void coordinator.sync();
    };
    const visible = () => { if (document.visibilityState === 'visible') sync(); };
    const unsubscribe = onTokenRefreshed(sync);
    window.addEventListener('focus', sync);
    document.addEventListener('visibilitychange', visible);
    return () => {
      unsubscribe();
      window.removeEventListener('focus', sync);
      document.removeEventListener('visibilitychange', visible);
      coordinator.dispose();
    };
  }, [authenticated]);

  async function signIn(credentials) {
    setNotice('');
    setProfileError('');
    const profile = await login(credentials);
    if (hasAccessToken()) setUser(profile);
  }
  async function signOut() {
    await logout();
    if (!hasAccessToken()) {
      setUser(null);
      setNotice('');
      setProfileError('');
    }
  }
  return <AuthContext.Provider value={{ user, loading, notice, profileError, signIn, signOut,
    can: (...codes) => hasAny(user, codes) }}>{children}</AuthContext.Provider>;
}
export const useAuth = () => useContext(AuthContext);
