import test from 'node:test';
import assert from 'node:assert/strict';
import {sessionId,sameSession,canRetry} from '../src/auth/sessionPolicy.js';
import {hasAny,availablePages} from '../src/auth/access.js';

const token = sid => 'header.' + Buffer.from(JSON.stringify({sid})).toString('base64url') + '.signature';
test('extracts session ID without using claims for permissions',()=>{
  assert.equal(sessionId(token('session-a')),'session-a');
  assert.equal(sessionId('invalid'),null);
});
test('refresh stays within the same session',()=>{
  assert.equal(sameSession(token('session-a'),token('session-a')),true);
  assert.equal(sameSession(token('session-a'),token('session-b')),false);
  assert.equal(sameSession(null,token('session-a')),true);
  assert.equal(sameSession(null,'invalid'),false);
});
test('retry only one 401 in the current session',()=>{
  const config={_sessionGeneration:3,_sentToken:'access'};
  assert.equal(canRetry(401,config,3),true);
  assert.equal(canRetry(403,config,3),false);
  assert.equal(canRetry(401,{...config,_retried:true},3),false);
  assert.equal(canRetry(401,config,4),false);
  assert.equal(canRetry(401,{...config,signal:{aborted:true}},3),false);
});
test('roles do not determine frontend permissions',()=>{
  const user={roles:['administrador'],permissions:[]};
  assert.equal(hasAny(user,['manage_access']),false);
  assert.equal(availablePages(user).length,0);
});
test('custom driver permissions show only authorized pages',()=>{
  const user={roles:['custom'],permissions:['accounts.view_own_routes','accounts.register_readings']};
  const pages=availablePages(user).map(p=>p.id);
  assert.ok(pages.includes('monitor'));
  assert.ok(pages.includes('readings'));
  assert.ok(!pages.includes('dashboard'));
  assert.ok(!pages.includes('roles'));
});
test('anonymous users have no navigation',()=>{
  assert.equal(hasAny(null,[]),false);
  assert.deepEqual(availablePages(null),[]);
});
