import test from 'node:test';
import assert from 'node:assert/strict';
import {positionOf,findVehicle,visibleVehicles,monitorHref,monitorSnapshot} from '../src/fleetSelection.js';
import {parsePageLocation} from '../src/dashboardLinks.js';

const a={id:1,code:'CAM-01',latitude:-42.48,longitude:-73.76};
const b={id:2,code:'CAM-02',latitude:-41.47,longitude:-72.94};
test('select by stable id, independent of list order',()=>{
  assert.equal(findVehicle([a,b],'2'),b);
  assert.equal(findVehicle([b,a],2),b);
  assert.equal(findVehicle([a],2),null);
});
test('selected map shows only the chosen vehicle',()=>{
  assert.deepEqual(visibleVehicles([a,b],'2'),[b]);
  assert.deepEqual(visibleVehicles([a,b],''),[a,b]);
  assert.deepEqual(visibleVehicles([a,b],99),[]);
});
test('position remains linked to current selected vehicle after refresh',()=>{
  const moved={...b,latitude:-41.471};
  assert.deepEqual(positionOf(findVehicle([a,moved],'2')),[-41.471,-72.94]);
});
test('absent, malformed or out of bounds coordinates are never plotted',()=>{
  for(const v of [null,{}, {latitude:null,longitude:0},{latitude:'-42',longitude:0},
    {latitude:91,longitude:0},{latitude:0,longitude:-181},{latitude:NaN,longitude:0}])
    assert.equal(positionOf(v),null);
  assert.deepEqual(positionOf({latitude:0,longitude:0}),[0,0]);
});
test('catalog and incident links retain selected id',()=>{
  assert.deepEqual(parsePageLocation('#dashboard?truck=2'),{page:'monitor',filters:{truck:'2'}});
  assert.deepEqual(parsePageLocation('#incidents?status=ABIERTA&truck=2'),{page:'incidents',filters:{status:'ABIERTA',truck:'2'}});
  assert.deepEqual(parsePageLocation('#dashboard?truck=invalid'),{page:'dashboard',filters:{}});
});

test('new dashboard and catalog links open the monitor',()=>{
  assert.equal(monitorHref(2),'#monitor?truck=2');
  assert.equal(monitorHref('bad'),'#monitor');
  assert.deepEqual(parsePageLocation(monitorHref(2)),{page:'monitor',filters:{truck:'2'}});
  assert.deepEqual(parsePageLocation('#dashboard'),{page:'dashboard',filters:{}});
});
test('monitor snapshot rejects stale, mismatched or failed queries',()=>{
  const data={truck:2,vehicle:{...b,is_active:true},thermal_state:'NORMAL',temperature_c:-20,monitoring_detail:null};
  assert.equal(monitorSnapshot(data,1),null);
  assert.equal(monitorSnapshot({...data,vehicle:a},2),null);
  assert.equal(monitorSnapshot(data,2,'No autorizado'),null);
  assert.equal(monitorSnapshot(null,2),null);
  assert.equal(monitorSnapshot(data,'2').monitoring_ok,true);
  assert.deepEqual(positionOf(monitorSnapshot({...data,vehicle:{...data.vehicle,latitude:-41.471}},2)),[-41.471,-72.94]);
});
test('inactive or unavailable monitoring does not become a positive state',()=>{
  const data={truck:2,vehicle:{...b,is_active:false},monitoring_detail:null};
  assert.equal(monitorSnapshot(data,2).monitoring_ok,false);
  assert.equal(monitorSnapshot({...data,vehicle:{...data.vehicle,is_active:true},monitoring_detail:'Sin lecturas'},2).monitoring_ok,false);
});
