// Coordinador de consultas del perfil. No almacena tokens ni decide permisos.
export function createProfileSync({ generation, load, apply, onError }) {
  let pending = null;
  let stopped = false;

  function sync() {
    if (stopped) return Promise.resolve();
    const expected = generation();
    if (pending?.generation === expected) return pending.promise;
    const job = { generation: expected, controller: new AbortController() };
    const current = () => !stopped && !job.controller.signal.aborted && generation() === expected;
    // Si hay un trabajo de otra sesión, cancelarlo antes de iniciar el nuevo.
    pending?.controller.abort();
    pending = job;
    job.promise = Promise.resolve().then(async () => {
      if (!current()) return;
      const profile = await load(job.controller.signal);
      if (current()) apply(profile);
    }).catch(error => {
      if (current()) onError(error, expected);
    }).finally(() => {
      if (pending === job) pending = null;
    });
    return job.promise;
  }

  function dispose() {
    stopped = true;
    pending?.controller.abort();
    pending = null;
  }

  return { sync, dispose };
}
