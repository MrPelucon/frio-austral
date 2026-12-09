// Los claims se leen únicamente para detectar cambio de sesión, nunca para autorizar.
export function sessionId(token) {
  try {
    const body = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const value = JSON.parse(atob(body)).sid;
    return typeof value === 'string' && value ? value : null;
  } catch {
    return null;
  }
}

export function sameSession(oldToken, newToken) {
  const next = sessionId(newToken);
  return Boolean(next && (!oldToken || sessionId(oldToken) === next));
}

export function canRetry(status, config, generation) {
  return Boolean(status === 401 && config && !config._retried && !config.signal?.aborted &&
    config._sessionGeneration === generation && config._sentToken);
}
