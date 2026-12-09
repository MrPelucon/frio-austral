import React,{useEffect,useState,useRef} from 'react';
import {useAuth} from '../auth/AuthContext.jsx';
import {PageTitle,Status,Message,useCatalog,useQuery,Field,Select,options,tempText} from '../components/ui.jsx';
import SensorAssignmentPanel from '../components/SensorAssignmentPanel.jsx';
import FleetMap from '../components/FleetMap.jsx';
import VehicleDetail,{VehicleSensors} from '../components/VehicleDetail.jsx';
import {monitorSnapshot} from '../fleetSelection.js';

export default function Monitor({initialTruck=''}){
  const {can}=useAuth(),trucks=useCatalog('/api/v1/trucks/');
  const [truck,setTruck]=useState(initialTruck),[sound,setSound]=useState(false),[manageTruck,setManageTruck]=useState(null);
  const audio=useRef(null),lastSignal=useRef('');
  useEffect(()=>{
    if(!truck&&!trucks.loading&&trucks.rows.length)setTruck(String(trucks.rows.find(row=>row.is_active)?.id??trucks.rows[0].id));
  },[trucks.rows,trucks.loading,truck]);
  const q=useQuery(truck?'/api/v1/trucks/'+truck+'/thermal/':null,{},5000);
  const vehicle=monitorSnapshot(q.data,truck,q.error),d=vehicle?q.data:null;
  const condition=vehicle?.thermal_state||'SIN_DATOS';

  function beep(){
    if(!audio.current||audio.current.state!=='running')return;
    const oscillator=audio.current.createOscillator(),gain=audio.current.createGain();
    oscillator.type='sine';oscillator.frequency.value=720;gain.gain.value=0.12;
    oscillator.connect(gain);gain.connect(audio.current.destination);
    oscillator.start();oscillator.stop(audio.current.currentTime+.3);
  }
  async function enableSound(){
    if(sound){setSound(false);return;}
    try{
      const Audio=window.AudioContext||window.webkitAudioContext;
      if(!Audio)return;
      if(!audio.current)audio.current=new Audio();
      await audio.current.resume();setSound(true);
    }catch{setSound(false);}
  }
  useEffect(()=>{
    const key=sound&&(['ALERTA_CRITICA','CADENA_ROTA'].includes(condition)||d?.preventive_warning)?truck+':'+(d?.preventive_warning?'PREVENTIVO':condition):'';
    if(key&&key!==lastSignal.current)beep();
    lastSignal.current=key;
  },[condition,truck,sound,d?.preventive_warning]);
  useEffect(()=>()=>{audio.current?.close().catch(()=>{});},[]);

  function reload(){trucks.reload();q.reload();}
  return <div className="monitor-page">
    <PageTitle title="Monitoreo térmico" description="Estado, sensores, ruta y ubicación del vehículo seleccionado.">
      {can('view_fleet')&&<a className="button secondary" href="#dashboard">Volver al dashboard</a>}
    </PageTitle>
    <Message error={trucks.error||q.error}/>
    <section className="panel monitor-toolbar">
      <Field label="Vehículo"><Select options={options(trucks.rows,r=>r.code+' · '+r.plate+(r.is_active?'':' · Inactivo'))} value={truck} onChange={v=>{setTruck(v);setManageTruck(null);}}/></Field>
      <div className="monitor-toolbar-actions">
        <button className="secondary" onClick={reload}>Actualizar</button>
        <button className="secondary" aria-pressed={sound} onClick={enableSound}>{sound?'Desactivar aviso sonoro':'Habilitar aviso sonoro'}</button>
      </div>
      <small className="muted">Actualización automática cada 5 segundos</small>
    </section>
    {!vehicle?<section className="panel"><p role="status" className="muted">{q.error?'No se pudo consultar el vehículo seleccionado. Seleccione otro o vuelva a intentar.':truck||trucks.loading?'Consultando vehículo…':'No tiene vehículos disponibles.'}</p></section>:<>
      <div className="monitor-layout">
        <section className="panel monitor-panel monitor-overview">
          <h2>Estado térmico y ficha</h2>
          <div className={'thermometer '+condition}>
            <div className="traffic" aria-hidden="true"><i className={condition==='NORMAL'?'on green':''}/><i className={condition==='PRECAUCION'?'on amber':''}/><i className={['ALERTA_CRITICA','CADENA_ROTA'].includes(condition)?'on red':''}/></div>
            <div><div className="temperature">{tempText(vehicle.temperature_c)}</div><Status value={condition}/></div>
          </div>
          {['ALERTA_CRITICA','CADENA_ROTA'].includes(condition)&&<p role="alert" className="notice error">Alerta térmica confirmada. Revise las incidencias y acciones correctivas.</p>}
          {d.preventive_warning&&<p role="status" className="monitoring-info preventive-warning">Advertencia preventiva: un sensor vigente supera −15 °C. Revise la refrigeración. Aún no es una alerta crítica confirmada.</p>}
          <VehicleDetail vehicle={vehicle} snapshot={d}/>
          <div className="row-actions vehicle-detail-actions">
            {can('register_readings')&&<a className="button primary small" href="#readings">Registrar lectura</a>}
            {can('view_fleet','view_all_routes','view_own_routes')&&<a className="button secondary small" href={'#alerts?status=ACTIVA&truck='+truck}>Ver alertas</a>}
            {can('view_all_routes','view_own_routes')&&<a className="button secondary small" href={'#incidents?status=ABIERTA&truck='+truck}>Ver incidencias</a>}
          </div>
          <p className="muted">Rango normal: −22 °C a −18 °C.</p>
        </section>
        <FleetMap fleet={[vehicle]} selectedId={truck}/>
      </div>
      <VehicleSensors snapshot={d} onManage={can('manage_monitoring')?()=>setManageTruck(vehicle.id):null}/>
      {can('manage_monitoring')&&manageTruck===vehicle.id&&<SensorAssignmentPanel key={vehicle.id} truck={vehicle} onClose={()=>setManageTruck(null)}/>}
      <p className="muted">Posición registrada o simulada. No implica GPS o BLE físico.</p>
    </>}
  </div>;
}
