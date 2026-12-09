import test from 'node:test';
import assert from 'node:assert/strict';
import {emptyState,restoreState,reconcileNotifications,markRead,notificationHref} from '../src/notifications/notificationPolicy.js';

const critical={id:'thermal:a',severity:'critical',destination:'alerts',truck:7};
const info={id:'monitoring:7',severity:'info',destination:'monitor',truck:7};
const warning={id:'sensor:1:MANTENIMIENTO',severity:'warning',destination:'monitor',truck:7};

test('only critical events create a toast',()=>{
  const result=reconcileNotifications([info,warning,critical],emptyState());
  assert.deepEqual(result.fresh,['thermal:a']);
});
test('polling and reload do not announce the same critical event twice',()=>{
  const initial=reconcileNotifications([critical],emptyState());
  const saved=restoreState(JSON.stringify(initial));
  assert.deepEqual(reconcileNotifications([critical],saved).fresh,[]);
});
test('a new thermal event is announced independently',()=>{
  const initial=reconcileNotifications([critical],emptyState());
  const next={...critical,id:'thermal:b'};
  assert.deepEqual(reconcileNotifications([critical,next],initial).fresh,['thermal:b']);
});
test('reading is idempotent and separate from alert resolution',()=>{
  const state=markRead(emptyState(),[critical.id,info.id,critical.id]);
  assert.deepEqual(state.read,[critical.id,info.id]);
  assert.deepEqual(reconcileNotifications([critical,info],state).fresh,[]);
});
test('recovered monitoring gap disappears and can recur unread',()=>{
  const state=markRead(emptyState(),[info.id]);
  const recovered=reconcileNotifications([],state);
  const recurrence=reconcileNotifications([info],recovered);
  assert.deepEqual(recurrence.read,[]);
  assert.deepEqual(recurrence.fresh,[]);
});
test('invalid storage falls back safely',()=>{
  assert.deepEqual(restoreState('broken'),emptyState());
  assert.deepEqual(restoreState('{"read":[1,"x","x"],"announced":null}'),{read:['x'],announced:[]});
});
test('links target the correct filtered module and reject invalid ids',()=>{
  assert.equal(notificationHref(critical),'#alerts?status=ACTIVA&truck=7');
  assert.equal(notificationHref(info),'#monitor?truck=7');
  assert.equal(notificationHref({...critical,truck:'7&other=x'}),'#alerts?status=ACTIVA');
});
