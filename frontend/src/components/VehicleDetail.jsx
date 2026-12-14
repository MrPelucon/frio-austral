import React,{useState} from 'react';
import {Status,tempText,dateText,Table,Pagination,useQuery} from './ui.jsx';

const field=(label,value)=><div className="vehicle-field" key={label}><dt>{label}</dt><dd>{value??'—'}</dd></div>;

export default function VehicleDetail({vehicle,snapshot}){
  const r=snapshot.route_detail;
  return <div className="vehicle-detail" aria-label={'Ficha de '+vehicle.code}>
    <div className="vehicle-detail-summary">
      <div><span className="eyebrow">Vehículo seleccionado</span><h3>{vehicle.code} <small>· {vehicle.plate}</small></h3><p>{vehicle.branch??'Sin sede'} · {vehicle.city??'Sin ciudad registrada'}</p></div>
    </div>
    <div className="vehicle-status-row">
      <Status value={vehicle.is_active?'ACTIVO':'INACTIVO'}/>
      <span className="status gray">{vehicle.state_label||vehicle.state}</span>
      <span className={'status '+(vehicle.monitoring_ok?'green':'gray')}>{vehicle.monitoring_ok?'Con monitoreo':'Sin monitoreo'}</span>
    </div>
    {snapshot.monitoring_detail&&<p className="monitoring-info">{snapshot.monitoring_detail}</p>}
    <dl className="vehicle-facts">
      {field('Conductor',r?.driver_name??'Sin conductor asignado')}
      {field('Ruta',r?r.code+' · '+r.name:'Sin ruta activa')}
      {field('Fecha de ruta',dateText(r?.date))}
      {field('Inicio de ruta',dateText(r?.started_at))}
      {field('Última medición',dateText(snapshot.recorded_at))}
      {field('Consulta de ficha',dateText(snapshot.checked_at))}
    </dl>
    <dl className="vehicle-counts">
      {field('Alertas activas',snapshot.active_alerts)}
      {field('Incidencias abiertas',snapshot.open_incidents)}
      {field('Incidencias resueltas',snapshot.resolved_incidents)}
    </dl>
  </div>;
}

export function Cargo({truck}) {
  const [page,setPage] = useState(1);
  const q = useQuery('/api/v1/trucks/'+truck+'/cargo/', {page}, 10000);
  return <section className="panel"><h2>Carga y despachos del camión</h2>
    {q.error && <p role="alert">{q.error}</p>}
    <Table rows={q.data?.results||[]} loading={q.loading} empty="Sin despachos registrados en la ruta vigente." columns={[
      {label:'Destinatario',key:'client'},{label:'Destino',key:'address'},
      {label:'Productos y kilos',render:r=>r.lines.length ? r.lines.map(l=><div key={l.product}>{l.product} · {l.kg} kg</div>) : r.description || 'Sin detalle de carga'},
      {label:'Estado de entrega',key:'state'}
    ]}/><Pagination data={q.data} page={page} setPage={setPage}/>
  </section>;
}

export function VehicleSensors({snapshot,onManage,showHistory}){
  return <section className="panel monitor-sensors">
    <div className="panel-heading"><h2>Sensores del vehículo ({snapshot.sensors.length})</h2><small>Última consulta: {dateText(snapshot.checked_at)}</small>{onManage&&<button className="secondary small" onClick={onManage}>Gestionar sensores</button>}</div>
    <Table rows={snapshot.sensors} empty="No hay sensores asignados." columns={[
      {label:'Sensor',render:s=>showHistory?<a href={'#readings?sensor='+s.sensor_id}>{s.code} · Historial</a>:s.code},{label:'Estado',render:s=><Status value={s.status}/>},
      {label:'Monitoreo',render:s=><span className={'status '+(s.monitoring_ok?'green':'gray')}>{s.monitoring_ok?'Con lecturas':'Sin datos vigentes'}</span>},
      {label:'Temperatura',render:s=>tempText(s.temperature_c)},{label:'Última muestra',render:s=>dateText(s.recorded_at)},{label:'Origen',key:'source'}
    ]}/>
    <p className="muted">Sin monitoreo indica sensor inactivo, muestra ausente o antigüedad superior a 10 minutos. SIMULADA identifica las capturas ficticias.</p>
  </section>;
}
