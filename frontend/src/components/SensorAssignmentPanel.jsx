import React,{useState} from 'react';
import {api} from '../api/client.js';
import {useCatalog,useMutation,Field,Select,options,Message,Status,Table} from './ui.jsx';

// Una sola interfaz para sensores, camiones, rutas y monitoreo.
// El servidor valida nuevamente los permisos y la asignación esperada.
export default function SensorAssignmentPanel({sensor=null,truck=null,onClose,onChange}){
  const sensors=useCatalog('/api/v1/sensors/'),trucks=useCatalog('/api/v1/trucks/',Boolean(sensor));
  const [target,setTarget]=useState('');
  const current=sensor?sensors.rows.find(r=>r.id===sensor.id):null;
  const available=sensors.rows.filter(r=>r.available_for_assignment);
  const assigned=truck?sensors.rows.filter(r=>String(r.assigned_truck_id)===String(truck.id)):[];
  const mutation=useMutation(()=>{setTarget('');sensors.reload();onChange?.();});
  const candidates=sensor?trucks.rows.filter(r=>r.is_active&&r.id!==current?.assigned_truck_id):available;
  const choices=sensor?options(candidates,r=>r.code+' · '+r.plate):options(candidates,r=>r.code);
  const selected=candidates.find(r=>String(r.id)===target);
  const ready=!sensors.loading&&!sensors.error&&!trucks.loading&&!trucks.error&&!mutation.busy;
  async function change(row,truckId){
    if(!row||!ready)return;
    if(row.current_assignment_id!=null&&!window.confirm(truckId==null?'¿Finalizar la asignación? Se conservará el historial.':'¿Cambiar de camión? Se cerrará la asignación anterior sin borrar su historial.'))return;
    const success=await mutation.run(()=>api.post('/api/v1/sensors/'+row.id+'/change-assignment/',{
      truck_id:truckId,expected_assignment_id:row.current_assignment_id??null
    }),truckId==null?'Asignación finalizada.':'Sensor asignado correctamente.');
    if(!success)sensors.reload();
  }
  async function submit(event){
    event.preventDefault();
    if(!selected)return;
    if(sensor&&current?.device_status==='ACTIVO')await change(current,selected.id);
    else if(truck?.is_active)await change(selected,truck.id);
  }
  return <section className="panel sensor-assignment-panel">
    <div className="panel-heading"><div><h2>{sensor?'Gestionar flota · '+sensor.code:'Gestionar sensores · '+truck.code}</h2><p className="muted">Asignaciones vigentes e historial protegido.</p></div><button className="secondary small" disabled={mutation.busy} onClick={onClose}>Cerrar</button></div>
    <Message error={sensors.error||trucks.error||mutation.error} success={mutation.success}/>
    {sensor&&!current&&!sensors.loading&&!sensors.error&&<p role="status">El sensor ya no está disponible para su cuenta.</p>}
    {sensor&&current&&<div className="assignment-current"><span>Flota actual: <strong>{current.assigned_truck_code||'Sin flota asignada'}</strong></span><Status value={current.status}/>{current.current_assignment_id!=null&&<button className="danger small" disabled={!ready} onClick={()=>change(current,null)}>Desasignar</button>}</div>}
    {sensor&&current&&current.device_status!=='ACTIVO'&&<p className="muted">Habilite el dispositivo en Sensores antes de realizar una nueva asignación.</p>}
    {truck&&<Table loading={sensors.loading} rows={assigned} empty="No hay sensores asignados." columns={[
      {label:'Sensor',key:'code'},{label:'Estado',render:r=><Status value={r.status}/>},
      {label:'Operaciones',render:r=><button className="danger small" disabled={!ready} onClick={()=>change(r,null)}>Desasignar</button>}
    ]}/>}
    {truck&&!truck.is_active&&<p className="muted">El camión está desactivado. No admite nuevas asignaciones.</p>}
    {((sensor&&current?.device_status==='ACTIVO')||truck?.is_active)&&<form className="assignment-inline-form" onSubmit={submit}>
      <Field label={sensor?'Flota de destino':'Sensor disponible'}><Select required options={choices} value={target} onChange={setTarget}/></Field>
      <button className="primary" disabled={!ready||!selected}>{sensor&&current?.current_assignment_id?'Cambiar flota':'Asignar sensor'}</button>
      {!candidates.length&&!sensors.loading&&!trucks.loading&&<span className="muted">No hay opciones disponibles.</span>}
    </form>}
    <p className="muted">No se eliminan mediciones ni asignaciones cerradas. Los cambios de monitoreo se reflejan en la próxima consulta.</p>
    <a className="button secondary small" href="#assignments">Ver historial de asignaciones</a>
  </section>;
}
