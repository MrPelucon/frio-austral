import React,{useState} from 'react';
import {useAuth} from '../auth/AuthContext.jsx';
import {Field,Select,options,useCatalog,iso,labels} from './ui.jsx';
export default function HistoryFilters({states,onApply,allowSource=false,initialFilters={}}){
 const {can}=useAuth();
 const sensorAccess=can('view_all_routes','view_own_routes','manage_monitoring');
 const trucks=useCatalog('/api/v1/trucks/'),sensors=useCatalog('/api/v1/sensors/',sensorAccess),branches=useCatalog('/api/v1/branches/');
 const [form,setForm]=useState(()=>({...initialFilters}));
 const set=(key,value)=>setForm(f=>({...f,[key]:value}));
 function submit(e){e.preventDefault();const params={};for(const [key,value] of Object.entries(form)){if(value)params[key]=['start','end'].includes(key)?iso(value):value;}onApply(params);}
 return <form className="filters" onSubmit={submit}><Field label="Vehículo"><Select options={options(trucks.rows)} value={form.truck} onChange={v=>set('truck',v)} placeholder="Todos"/></Field>{sensorAccess&&<Field label="Sensor"><Select options={options(sensors.rows)} value={form.sensor} onChange={v=>set('sensor',v)} placeholder="Todos"/></Field>}<Field label="Sede"><Select options={options(branches.rows)} value={form.branch} onChange={v=>set('branch',v)} placeholder="Todas"/></Field><Field label="Desde"><input type="datetime-local" value={form.start||''} onChange={e=>set('start',e.target.value)}/></Field><Field label="Hasta"><input type="datetime-local" value={form.end||''} onChange={e=>set('end',e.target.value)}/></Field><Field label="Estado"><Select options={states.map(value=>({value,label:labels[value]||value}))} value={form.status} onChange={v=>set('status',v)} placeholder="Todos"/></Field>{allowSource&&<Field label="Origen"><Select options={['LEGACY','SIMULADA','SENSOR'].map(value=>({value,label:value}))} value={form.source} onChange={v=>set('source',v)} placeholder="Todos"/></Field>}<div className="row-actions"><button className="primary">Filtrar</button><button type="button" className="secondary" onClick={()=>{setForm({});onApply({});}}>Limpiar</button></div>{(trucks.error||sensors.error||branches.error)&&<small role="alert">No se pudieron cargar todos los catálogos de filtros.</small>}</form>;
}
