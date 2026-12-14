import React,{useEffect,useState} from 'react';
import {api} from '../api/client.js';
import SensorAssignmentPanel from '../components/SensorAssignmentPanel.jsx';
import {monitorHref} from '../fleetSelection.js';
import {useAuth} from '../auth/AuthContext.jsx';
import {PageTitle,Message,Table,Pagination,Field,Select,options,useQuery,useCatalog,useMutation,Status,labels,dateText,today,localDateTime,iso} from '../components/ui.jsx';

const stateOptions=['BODEGA','RUTA','ENTREGADO','RECHAZADO'];
const sensorOptions=['ACTIVO','INACTIVO','MANTENIMIENTO'];
const selectValues=values=>values.map(value=>({value,label:labels[value]||value}));
const configs={
  branches:{title:'Sedes',desc:'Catálogo de sedes administrativas.',permission:'manage_fleet',fields:[['code','Código'],['name','Nombre'],['city','Ciudad'],['is_active','Activa','check']],columns:[['Código','code'],['Nombre','name'],['Ciudad','city'],['Activa','is_active']],initial:{code:'',name:'',city:'',is_active:true}},
  trucks:{title:'Camiones',desc:'Vehículos refrigerados, sede y condición operacional.',permission:'manage_fleet',fields:[['code','Código'],['plate','Patente'],['city','Ciudad actual'],['branch','Sede','branch'],['state','Estado','state'],['latitude','Latitud','number'],['longitude','Longitud','number'],['is_active','Activo','check']],columns:[['Código','code'],['Patente','plate'],['Ciudad','city'],['Sede','branch_name'],['Estado','state'],['Chofer','assigned_driver_name'],['Activo','is_active']],initial:{code:'',plate:'',city:'',branch:'',state:'BODEGA',latitude:'',longitude:'',is_active:true}},
  sensors:{title:'Sensores',desc:'Dispositivos térmicos y disponibilidad.',permission:'manage_monitoring',fields:[['code','Identificador'],['status','Estado del dispositivo','sensorStatus'],['description','Descripción','optional']],columns:[['Código','code'],['Estado','status'],['Flota asignada','assigned_truck_code'],['Descripción','description']],initial:{code:'',status:'ACTIVO',description:''}},
  routes:{title:'Rutas',desc:'Asignación de vehículo y conductor; historial protegido.',permission:'manage_fleet',fields:[['code','Código'],['name','Nombre'],['truck','Camión','truck'],['driver','Conductor','driver'],['date','Fecha','date'],['started_at','Inicio','datetime-local'],['ended_at','Término','datetime-local'],['is_active','Activa','check']],columns:[['Código','code'],['Nombre','name'],['Camión','truck_code'],['Chofer','driver_name'],['Fecha','date'],['Activa','is_active']],initial:{code:'',name:'',truck:'',driver:'',date:today(),started_at:'',ended_at:'',is_active:true}},
  assignments:{title:'Asignaciones',desc:'Vincule sensores a vehículos y conserve su historial.',permission:'manage_monitoring',fields:[['sensor_id','Sensor','sensor'],['truck_id','Vehículo','truck'],['started_at','Inicio (opcional)','datetime-local']],columns:[['Sensor','sensor_code'],['Camión','truck_code'],['Inicio','started_at'],['Término','ended_at']],initial:{sensor_id:'',truck_id:'',started_at:''}},
};
function formatField(key,type,row){
  const value=key==='status'&&row.device_status!==undefined?row.device_status:row[key];
  return type==='datetime-local'?(value?localDateTime(new Date(value)):''):value??'';
}
function payload(type,form,config){
  const result={};
  for(const [key,,kind] of config.fields){
    let value=form[key];
    if(kind==='datetime-local'){if(type==='assignments'&&!value)continue;value=iso(value);}
    if(['branch','truck','driver','sensor'].includes(kind))value=value===''?null:Number(value);
    if(kind==='number')value=value===''?null:Number(value);
    result[key]=value;
  }
  return result;
}
export default function CatalogPage({type,initialFilters={}}){
  const config=configs[type],{can}=useAuth(),write=can(config.permission);
  const [page,setPage]=useState(1),[editing,setEditing]=useState(null),[form,setForm]=useState(null),[filter,setFilter]=useState(initialFilters.status||''),[active,setActive]=useState(initialFilters.is_active||''),[monitoring,setMonitoring]=useState(initialFilters.monitoring||''),[assignmentPanel,setAssignmentPanel]=useState(null),[branchFilter,setBranchFilter]=useState(initialFilters.branch||'');
  const manageSensors=can('manage_monitoring');
  const path='/api/v1/'+type+'/';
  const params={page};if(filter&&['trucks','sensors'].includes(type))params.status=filter;
  if(type==='trucks'&&branchFilter)params.branch=branchFilter;
  if(type==='trucks'&&active)params.is_active=active;
  if(type==='trucks'&&monitoring)params.monitoring=monitoring;
  const q=useQuery(path,params,type==='sensors'?5000:0),branches=useCatalog('/api/v1/branches/',type==='trucks'),
    trucks=useCatalog('/api/v1/trucks/',(write&&['routes','assignments','sensors'].includes(type))||(type==='routes'&&manageSensors)),
    sensors=useCatalog('/api/v1/sensors/',write&&type==='assignments'),
    drivers=useCatalog('/api/v1/drivers/',write&&type==='routes');
  const mutation=useMutation(()=>{q.reload();if(type==='assignments')sensors.reload();});
  const change=(key,value)=>setForm(f=>({...f,[key]:value,...(type==='sensors'&&key==='status'&&value!=='ACTIVO'?{initial_truck_id:''}:{})}));
  useEffect(()=>{
    if (!form && !assignmentPanel) return;
    const close = event=>{event.preventDefault();setForm(null);setAssignmentPanel(null);};
    window.addEventListener('frio-back',close);
    return ()=>window.removeEventListener('frio-back',close);
  },[form,assignmentPanel]);
  useEffect(()=>{if(form)document.getElementById('catalog-editor')?.scrollIntoView({block:'start'});},[Boolean(form),editing?.id]);
  function edit(row){setAssignmentPanel(null);setEditing(row);setForm(Object.fromEntries(config.fields.map(([key,,kind])=>[key,formatField(key,kind,row)])));}
  function create(){setAssignmentPanel(null);setEditing(null);setForm({...config.initial,...(type==='routes'?{date:today()}: {}),...(type==='sensors'?{initial_truck_id:''}:type==='trucks'&&branchFilter?{branch:branchFilter}:{})});}
  async function submit(e){
    e.preventDefault();
    const data=payload(type,form,config);
    if(type==='sensors'&&!editing&&form.initial_truck_id)data.initial_truck_id=Number(form.initial_truck_id);
    if(await mutation.run(()=>editing?api.patch(path+editing.id+'/',data):api.post(path,data))){setForm(null);setEditing(null);}
  }
  function disable(row){
    if(!window.confirm(type==='assignments'?'¿Cerrar la asignación y conservar su historial?':'¿Desactivar este registro sin eliminar su historial?'))return;
    mutation.run(()=>type==='assignments'?api.post(path+row.id+'/close/',{}):api.delete(path+row.id+'/'),'Registro actualizado.');
  }
  const choices={branch:options(branches.rows.filter(r=>r.is_active||r.id===editing?.branch)),truck:options(trucks.rows.filter(r=>r.is_active||r.id===editing?.truck)),sensor:options(sensors.rows.filter(r=>r.available_for_assignment===true)),driver:options(drivers.rows.filter(r=>r.is_active),r=>r.name+' · '+r.username),state:selectValues(stateOptions),sensorStatus:selectValues(sensorOptions)};
  const columns=config.columns.map(([label,key])=>({label,render:r=>key==='assigned_truck_code'?(r.assigned_truck_id!=null?<a className="vehicle-select-button" href={monitorHref(r.assigned_truck_id)}>{r.assigned_truck_code}</a>:<span className="muted">Sin flota asignada</span>):key==='is_active'?<Status value={r[key]?'ACTIVO':'INACTIVO'}/>:['state','status'].includes(key)?<Status value={r[key]}/>:(key==='date'||key.endsWith('_at'))?dateText(r[key]):r[key]??'—'}));
  if(type==='sensors'&&can('view_all_routes','view_own_routes')) columns.push({label:'Historial',render:r=><a className="button secondary small" href={'#readings?sensor='+r.id}>Ver lecturas</a>});
  if(type==='trucks'&&can('view_fleet','view_all_routes','view_own_routes','manage_monitoring'))columns.push({label:'Detalle',render:r=><a className="button secondary small" href={monitorHref(r.id)}>Ver ficha</a>});
  if(type==='branches'&&can('view_fleet','view_all_routes','manage_fleet','manage_monitoring'))columns.push({label:'Flota',render:r=><a className="button secondary small" href={'#trucks?branch='+r.id}>Ver camiones</a>});
  if(manageSensors&&['sensors','trucks','routes'].includes(type))columns.push({label:'Asignación',render:r=>type==='sensors'?<button className="secondary small" onClick={()=>{setForm(null);setAssignmentPanel({sensor:r});}}>Gestionar flota</button>:type==='trucks'?<button className="secondary small" onClick={()=>{setForm(null);setAssignmentPanel({truck:r});}}>Gestionar sensores</button>:<button className="secondary small" disabled={!trucks.rows.some(t=>t.id===r.truck)} onClick={()=>{setForm(null);setAssignmentPanel({truck:trucks.rows.find(t=>t.id===r.truck)});}}>Sensores del camión</button>});
  if(type==='trucks'&&monitoring==='missing')columns.push({label:'Motivo sin monitoreo',render:r=>r.monitoring_detail||'—'});
  if(write)columns.push({label:'Operaciones',render:r=><div className="row-actions">{type!=='assignments'&&!(type==='routes'&&r.ended_at)&&<button className="secondary small" disabled={mutation.busy} onClick={()=>edit(r)}>{type==='sensors'?'Editar sensor':'Editar'}</button>}{((type==='assignments'&&!r.ended_at)||(['branches','trucks'].includes(type)&&r.is_active)||(type==='sensors'&&r.device_status!=='INACTIVO'))&&<button className="danger small" disabled={mutation.busy} onClick={()=>disable(r)}>{type==='assignments'?'Cerrar':type==='sensors'&&!r.assigned_truck_id?'Deshabilitar':'Desactivar'}</button>}</div>});
  return <><PageTitle title={config.title} description={config.desc}>{write&&<button className="primary" onClick={create}>+ Nuevo registro</button>}</PageTitle><Message error={q.error||mutation.error||branches.error||trucks.error||sensors.error||drivers.error} success={mutation.success}/>
    {assignmentPanel&&manageSensors&&<SensorAssignmentPanel key={assignmentPanel.sensor?'s'+assignmentPanel.sensor.id:'t'+assignmentPanel.truck.id} {...assignmentPanel} onClose={()=>setAssignmentPanel(null)} onChange={q.reload}/>}
    {form&&<section id="catalog-editor" className="panel"><div className="panel-heading"><h2>{editing?(type==='sensors'?'Editar sensor · '+editing.code:'Editar registro'):'Nuevo registro'}</h2><button className="secondary" onClick={()=>setForm(null)} disabled={mutation.busy}>Cancelar</button></div><form onSubmit={submit} className="form-grid">
    {config.fields.map(([key,label,kind])=><Field key={key} label={label}>{kind==='check'?<input type="checkbox" checked={Boolean(form[key])} onChange={e=>change(key,e.target.checked)}/>:choices[kind]?<Select required options={choices[kind]} value={form[key]} onChange={v=>change(key,v)}/>:<input type={kind==='driver'?'number':kind==='optional'||!kind?'text':kind} step={kind==='number'?'any':undefined} required={!['optional','number','datetime-local'].includes(kind)} value={form[key]??''} onChange={e=>change(key,e.target.value)}/>}</Field>)}
    {type==='sensors'&&!editing&&<Field label="Flota asignada (opcional)"><Select options={options(trucks.rows.filter(r=>r.is_active),r=>r.code+' · '+r.plate)} value={form.initial_truck_id} disabled={form.status!=='ACTIVO'} onChange={v=>change('initial_truck_id',v)} placeholder="Sin flota asignada"/></Field>}
    {type==='sensors'&&<p className="muted" style={{gridColumn:'1/-1'}}>Un dispositivo habilitado puede asignarse a un camión. Sin asignación vigente, su estado operativo será Inactivo. Para impedir nuevas asignaciones, seleccione INACTIVO o MANTENIMIENTO.</p>}
    <div className="form-footer"><button className="primary" disabled={mutation.busy}>{mutation.busy?'Guardando…':'Guardar cambios'}</button></div></form></section>}
    <section className="panel"><div className="panel-heading"><h2>Registros</h2>{type==='trucks'&&<Field label="Sede"><Select options={options(branches.rows,r=>r.name)} value={branchFilter} onChange={v=>{setBranchFilter(v);setPage(1);}} placeholder="Todas las sedes"/></Field>}{type==='trucks'&&<Field label="Disponibilidad"><Select options={[{value:'true',label:'Solo activos'},{value:'false',label:'Solo inactivos'}]} value={active} onChange={v=>{setActive(v);if(v!=='true')setMonitoring('');setPage(1);}} placeholder="Todos los vehículos"/></Field>}{type==='trucks'&&<Field label="Monitoreo"><Select options={[{value:'missing',label:'Sin monitoreo'}]} value={monitoring} onChange={v=>{setMonitoring(v);if(v==='missing')setActive('true');setPage(1);}} placeholder="Todos"/></Field>}{['trucks','sensors'].includes(type)&&<Select options={selectValues(type==='trucks'?stateOptions:sensorOptions)} value={filter} onChange={v=>{setFilter(v);setPage(1);}} placeholder="Todos los estados"/>}{type==='trucks'&&(active||monitoring||filter||branchFilter)&&<button className="secondary" onClick={()=>{setActive('');setMonitoring('');setFilter('');setBranchFilter('');setPage(1);}}>Limpiar filtros</button>}<button className="secondary" onClick={q.reload}>Actualizar</button></div>{type==='sensors'&&<p className="muted sensor-catalog-note">Estado operativo: un sensor sin flota asignada se muestra inactivo. La habilitación del dispositivo se configura al editarlo.</p>}{type==='trucks'&&monitoring==='missing'&&<p className="muted">Vehículos activos sin sensor o ruta activa, sin mediciones o con lecturas de más de 10 minutos de antigüedad.</p>}<Table columns={columns} rows={q.data?.results||[]} loading={q.loading}/><Pagination data={q.data} page={page} setPage={setPage}/></section></>;
}
