import test from 'node:test';
import assert from 'node:assert/strict';
import {dateText, localDateTime, iso} from '../src/dates.js';
import {parsePageLocation} from '../src/dashboardLinks.js';

test('la fecha de ruta conserva su día de calendario', ()=>{
  assert.equal(dateText('2026-07-01'),'01/07/2026');
  assert.equal(dateText(null),'—');
});

test('horario de Chile en verano e invierno con conversión de ida y vuelta', ()=>{
  for(const [utc,local] of [['2026-07-01T02:30:00.000Z','2026-06-30T22:30'],['2026-12-11T02:30:00.000Z','2026-12-10T23:30']]){
    assert.equal(localDateTime(new Date(utc)),local);
    assert.equal(iso(local),utc);
  }
  assert.equal(dateText('2026-12-11T02:30:00Z'),'10/12/2026 23:30');
});

test('la ficha de termómetro conserva id y los estados conservan el filtro', ()=>{
  assert.deepEqual(parsePageLocation('#readings?sensor=12').filters,{sensor:'12'});
  assert.deepEqual(parsePageLocation('#readings?sensor=-1').filters,{});
  for(const state of ['BODEGA','RUTA','ENTREGADO','RECHAZADO']){
    assert.deepEqual(parsePageLocation('#trucks?status='+state+'&is_active=true').filters,{status:state,is_active:'true'});
  }
});
