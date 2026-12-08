import axios from 'axios';
import { sameSession, canRetry } from '../auth/sessionPolicy.js';

const baseURL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const auth = axios.create({ baseURL, withCredentials: true, timeout: 15000 });
export const api = axios.create({ baseURL, timeout: 15000 });
let access = null;
let csrf = null;
let pending = null;
let generation = 0;
let onExpired = () => {};
const refreshListeners = new Set();

export const sessionGeneration = () => generation;
export const hasAccessToken = () => Boolean(access);

export function onTokenRefreshed(callback) {
  refreshListeners.add(callback);
  return () => refreshListeners.delete(callback);
}

export function expireSession(expected) {
  if (expected !== generation) return;
  clearSession();
  onExpired();
}
const channel = typeof window !== 'undefined' && typeof BroadcastChannel !== 'undefined'
  ? new BroadcastChannel('friotrack-session') : null;
channel?.addEventListener('message', event => {
  if (event.data === 'session-changed') {
    clearSession();
    onExpired();
  }
});

export function onSessionExpired(callback) {
  onExpired = callback;
  return () => { onExpired = () => {}; };
}

export function clearSession() {
  generation += 1;
  access = null;
  csrf = null;
}

async function csrfHeader() {
  if (!csrf) csrf = (await auth.get('/api/auth/csrf/')).data.csrfToken;
  return { 'X-CSRFToken': csrf };
}

async function cookieOperation(fn) {
  // Serializa rotaciones entre pestañas cuando Web Locks está disponible.
  return globalThis.navigator?.locks
    ? navigator.locks.request('friotrack-auth', fn)
    : fn();
}

export async function login(credentials) {
  return cookieOperation(async () => {
    csrf = null;
    const response = await auth.post('/api/auth/login/', credentials, { headers: await csrfHeader() });
    generation += 1;
    access = response.data.access;
    csrf = response.data.csrfToken;
    channel?.postMessage('session-changed');
    return response.data.user;
  });
}

export function refresh() {
  if (!pending) {
    const expected = generation;
    const previousToken = access;
    pending = cookieOperation(async () => {
      if (expected !== generation) throw new Error('Sesión modificada');
      // Obtener CSRF actualizado, incluso si otra pestaña inició sesión.
      csrf = null;
      const { data } = await auth.post('/api/auth/refresh/', {}, { headers: await csrfHeader() });
      if (expected !== generation) throw new Error('Sesión modificada');
      if (!sameSession(previousToken, data.access)) {
        clearSession();
        onExpired();
        throw new Error('La sesión cambió en otra pestaña. Inicie sesión nuevamente.');
      }
      access = data.access;
      csrf = data.csrfToken;
      // No esperar /me aquí: su interceptor puede estar esperando este refresh.
      for (const listener of refreshListeners) queueMicrotask(listener);
      return access;
    }).finally(() => { pending = null; });
  }
  return pending;
}

export async function logout() {
  return cookieOperation(async () => {
    csrf = null;
    const headers = await csrfHeader();
    if (access) headers.Authorization = 'Bearer ' + access;
    const expected = generation;
    await auth.post('/api/auth/logout/', {}, { headers });
    if (expected === generation) clearSession();
    channel?.postMessage('session-changed');
  });
}

api.interceptors.request.use(config => {
  // No enviar el Bearer a un host distinto de la API configurada.
  const root = new URL(baseURL, globalThis.location?.origin || 'http://127.0.0.1:8000');
  const target = new URL(config.url, root);
  if (target.origin !== root.origin) throw new Error('Destino API no autorizado');
  if (config._retried && config._sessionGeneration !== generation) throw new Error('Sesión modificada');
  config._sessionGeneration = generation;
  config._sentToken = access;
  if (access) config.headers.set('Authorization', 'Bearer ' + access);
  else config.headers.delete('Authorization');
  return config;
});

api.interceptors.response.use(response => response, async error => {
  const config = error.config;
  if (!canRetry(error.response?.status, config, generation)) throw error;
  config._retried = true;
  try {
    if (config._sentToken === access) await refresh();
  } catch (refreshError) {
    if (refreshError.response?.status === 401 && config._sessionGeneration === generation) {
      expireSession(config._sessionGeneration);
    }
    throw refreshError;
  }
  if (config._sessionGeneration !== generation || config.signal?.aborted) throw error;
  return api.request(config);
});

export async function listAll(path, params = {}, signal) {
  const rows = [];
  let page = 1;
  while (page <= 100) {
    const { data } = await api.get(path, { params: { ...params, page }, signal });
    if (Array.isArray(data)) return data;
    rows.push(...data.results);
    if (!data.next) return rows;
    page += 1;
  }
  throw new Error('Catálogo demasiado grande; acote la consulta.');
}

export function errorMessage(error) {
  if (error.code === 'ERR_CANCELED') return '';
  const status = error.response?.status;
  const data = error.response?.data;
  if (status === 403) return 'Acceso denegado o validación de seguridad fallida. ' + (data?.detail || '');
  if (status === 429) return 'Demasiadas solicitudes. Intente nuevamente más tarde.';
  if (!error.response) return error.message === 'Network Error' ? 'No se pudo conectar con la API.' : error.message;
  if (typeof data === 'string') return 'El servidor devolvió HTTP ' + status;
  if (data && typeof data === 'object') {
    return Object.entries(data).map(([key, val]) =>
      (key === 'detail' || key === 'non_field_errors' ? '' : key + ': ') +
      (typeof val === 'string' ? val : Array.isArray(val) ? val.join('; ') : JSON.stringify(val))
    ).join(' · ');
  }
  return 'Error HTTP ' + status;
}
