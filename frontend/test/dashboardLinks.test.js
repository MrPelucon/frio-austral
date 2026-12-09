import test from 'node:test';
import assert from 'node:assert/strict';
import {dashboardCards,cardHref,parsePageLocation} from '../src/dashboardLinks.js';

test('six KPI cards with the requested filters',()=>{
  assert.equal(dashboardCards.length,6);
  assert.deepEqual(dashboardCards.map(card=>cardHref(card)),[
    '#trucks?is_active=true','#trucks?is_active=true&monitoring=current','#trucks?is_active=true&monitoring=missing','#alerts?status=ACTIVA','#incidents?status=ABIERTA','#incidents?status=RESUELTA'
  ]);
});
test('each quick link round trips its filter',()=>{
  for(const card of dashboardCards)assert.deepEqual(parsePageLocation(cardHref(card)),{page:card.page,filters:card.filter});
});
test('regular sidebar link clears filters',()=>{
  assert.deepEqual(parsePageLocation('#incidents'),{page:'incidents',filters:{}});
});
test('unrecognized or invalid hash parameters are ignored',()=>{
  assert.deepEqual(parsePageLocation('#alerts?status=unknown&truck=bad'),{page:'alerts',filters:{}});
  assert.deepEqual(parsePageLocation('#trucks?is_active=bad'),{page:'trucks',filters:{}});
});

test('missing monitoring always targets active vehicles',()=>{
  assert.deepEqual(parsePageLocation('#trucks?is_active=false&monitoring=missing'),{page:'trucks',filters:{is_active:'true',monitoring:'missing'}});
  assert.deepEqual(parsePageLocation('#trucks?monitoring=unknown'),{page:'trucks',filters:{}});
});

test('monitoring gaps are not a filter in the thermal alerts page',()=>{
  assert.deepEqual(parsePageLocation('#alerts?status=SIN_MONITOREO'),{page:'alerts',filters:{}});
});

test('notification links preserve the selected vehicle',()=>{
  assert.deepEqual(parsePageLocation('#alerts?status=ACTIVA&truck=3'),{page:'alerts',filters:{status:'ACTIVA',truck:'3'}});
  assert.deepEqual(parsePageLocation('#monitor?truck=3'),{page:'monitor',filters:{truck:'3'}});
  assert.deepEqual(parsePageLocation('#monitor?truck=-3'),{page:'monitor',filters:{}});
});

test('branch link filters trucks without changing dashboard quick links',()=>{
  assert.deepEqual(parsePageLocation('#trucks?branch=3'),{page:'trucks',filters:{branch:'3'}});
  assert.deepEqual(parsePageLocation('#trucks?branch=-3'),{page:'trucks',filters:{}});
  assert.deepEqual(parsePageLocation('#trucks?branch=3&monitoring=missing'),{page:'trucks',filters:{branch:'3',is_active:'true',monitoring:'missing'}});
});

test('current monitoring always restricts to active vehicles',()=>{
  assert.deepEqual(parsePageLocation('#trucks?is_active=false&monitoring=current'),{page:'trucks',filters:{is_active:'true',monitoring:'current'}});
});
