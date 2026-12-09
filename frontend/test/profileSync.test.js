import test from 'node:test';
import assert from 'node:assert/strict';
import { createProfileSync } from '../src/auth/profileSync.js';

function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

test('focus and refresh share an in-flight profile request', async () => {
  const result = deferred(), profiles = [];
  let calls = 0;
  const sync = createProfileSync({
    generation: () => 1,
    load: () => { calls++; return result.promise; },
    apply: profile => profiles.push(profile),
    onError: assert.fail,
  });
  const first = sync.sync(), second = sync.sync();
  assert.equal(first, second);
  result.resolve({ permissions: ['accounts.view_fleet'] });
  await first;
  assert.equal(calls, 1);
  assert.deepEqual(profiles, [{ permissions: ['accounts.view_fleet'] }]);
});

test('profile from an older session cannot replace a newer one', async () => {
  const old = deferred(), recent = deferred(), profiles = [];
  let generation = 1, calls = 0;
  const sync = createProfileSync({
    generation: () => generation,
    load: () => (++calls === 1 ? old.promise : recent.promise),
    apply: profile => profiles.push(profile),
    onError: assert.fail,
  });
  const first = sync.sync();
  await Promise.resolve();
  generation = 2;
  const second = sync.sync();
  recent.resolve({ id: 2 });
  await second;
  old.resolve({ id: 1 });
  await first;
  assert.deepEqual(profiles, [{ id: 2 }]);
});

test('logout invalidates a pending profile response', async () => {
  const result = deferred();
  let generation = 1;
  const sync = createProfileSync({
    generation: () => generation,
    load: () => result.promise,
    apply: assert.fail,
    onError: assert.fail,
  });
  const pending = sync.sync();
  await Promise.resolve();
  generation++;
  result.resolve({ id: 1 });
  await pending;
});

test('transient failure permits a later profile update', async () => {
  let calls = 0;
  const errors = [], profiles = [];
  const sync = createProfileSync({
    generation: () => 1,
    load: async () => {
      if (++calls === 1) throw new Error('offline');
      return { permissions: [] };
    },
    apply: profile => profiles.push(profile),
    onError: error => errors.push(error.message),
  });
  await sync.sync();
  await sync.sync();
  assert.deepEqual(errors, ['offline']);
  assert.deepEqual(profiles, [{ permissions: [] }]);
});

test('cleanup aborts a request and discards late failures', async () => {
  const result = deferred();
  let signal;
  const sync = createProfileSync({
    generation: () => 1,
    load: value => { signal = value; return result.promise; },
    apply: assert.fail,
    onError: assert.fail,
  });
  const pending = sync.sync();
  await Promise.resolve();
  sync.dispose();
  assert.equal(signal.aborted, true);
  result.reject(new Error('aborted'));
  await pending;
  await sync.sync();
});
