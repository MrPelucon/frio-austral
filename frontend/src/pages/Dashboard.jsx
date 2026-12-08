import React from 'react';
import {monitorHref} from '../fleetSelection.js';
import FleetMap from '../components/FleetMap.jsx';
import {useAuth} from '../auth/AuthContext.jsx';
import {dashboardCards,cardHref} from '../dashboardLinks.js';
import {PageTitle,Status,Message,useQuery,Table,tempText,labels} from '../components/ui.jsx';
const colors={NORMAL:'#15803d',PRECAUCION:'#d97706',ALERTA_CRITICA:'#dc2626',CADENA_ROTA:'#991b1b',SIN_DATOS:'#94a3b8'};
export default function Dashboard(){
  const q=useQuery('/api/v1/dashboard/',{},10000),d=q.data;
  const {can}=useAuth();
  const fleet=d?.fleet||[];
  const total=Object.values(d?.thermal_distribution||{}).reduce((a,b)=>a+b,0);
  return <div className="dashboard-page"><PageTitle title="Dashboard de monitoreo" description="Resumen de condiciones térmicas y flota registrada."><button className="secondary" onClick={q.reload}>Actualizar</button></PageTitle><Message error={q.error}/>
    <section className="kpi-grid" aria-label="Accesos rápidos del dashboard">{dashboardCards.map(card=>{
      const content=<><span className="kpi-label">{card.label}</span><strong>{d?.[card.key]??'—'}</strong><small>{can(...card.permissions)?'Ver listado filtrado':'Datos de MySQL'}</small></>;
      return can(...card.permissions)?<a className={'kpi kpi-link kpi-'+card.tone} key={card.key} href={cardHref(card)} aria-label={card.label+': '+(d?.[card.key]??'sin datos')+'. Ver listado filtrado'}>{content}<span className="kpi-arrow" aria-hidden="true">›</span></a>:<article className={'kpi kpi-'+card.tone} key={card.key}>{content}</article>;
    })}</section>
    <div className="dashboard-charts"><section className="panel"><h2>Distribución térmica</h2><div className="stacked" role="img" aria-label="Distribución térmica de vehículos">{Object.entries(d?.thermal_distribution||{}).map(([key,n])=>n>0&&<span key={key} style={{width:(n/(total||1)*100)+'%',background:colors[key]}} title={labels[key]+': '+n}/>)}</div><div className="legend">{Object.entries(d?.thermal_distribution||{}).map(([key,n])=><div key={key}><i style={{background:colors[key]}}/>{labels[key]} <b>{n}</b></div>)}</div></section>
    <section className="panel"><h2>Condiciones por sede</h2><div className="branch-bars">{(d?.thermal_by_branch||[]).map(b=>{const count=Object.keys(colors).reduce((a,k)=>a+(b[k]||0),0);return <div key={b.branch_id??'none'}><div className="bar-label">{b.branch}<b>{count}</b></div><div className="stacked">{Object.keys(colors).map(k=>b[k]>0&&<span key={k} style={{width:b[k]/count*100+'%',background:colors[k]}} title={labels[k]+': '+b[k]}/>)}</div></div>})}{!d?.thermal_by_branch?.length&&<p className="muted">Sin datos de sedes.</p>}</div></section></div>
    <div className="dashboard-bottom">
      <FleetMap fleet={fleet} onSelect={id=>{location.hash=monitorHref(id);}}/>
      <section className="panel fleet-panel">
        <div className="panel-heading"><h2>Flota refrigerada</h2><small>Actualización cada 10 s · seleccione un camión para abrir Monitoreo</small></div>
        <Table loading={q.loading} rows={fleet} columns={[
          {label:'Camión',render:r=><a className="vehicle-select-button" href={monitorHref(r.id)} aria-label={'Monitorear '+r.code}>{r.code} ›</a>},
          {label:'Sede',key:'branch'},{label:'Ubicación',key:'city'},{label:'Conductor',key:'driver'},
          {label:'Temperatura',render:r=>tempText(r.temperature_c)},
          {label:'Condición',render:r=><><Status value={r.thermal_state}/>{r.monitoring_ok===false&&<span className="monitoring-warning">Sin monitoreo</span>}</>},
          {label:'Última muestra',render:r=>r.recorded_at?new Date(r.recorded_at).toLocaleString('es-CL'):'—'}
        ]}/>
      </section>
    </div>
  </div>;
}
