const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

export async function checkHealth(signal) {
  const response = await fetch(baseUrl + '/api/v1/health/', {
    headers: { Accept: 'application/json' },
    signal,
  });
  if (!response.ok) throw new Error('API o base de datos no disponible');
  const data = await response.json();
  if (data.status !== 'ok') throw new Error('Respuesta inesperada');
  return data;
}

export const legacyPortal = baseUrl + '/login/';
