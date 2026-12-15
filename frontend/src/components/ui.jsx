import React, { useEffect, useState } from 'react';
import { api, errorMessage, listAll } from '../api/client.js';

import {iso} from '../dates.js';
export {dateText, localDateTime, today, iso} from '../dates.js';
export const tempText = value => value == null ? '—' : Number(value).toFixed(1) + ' °C';

export const labels = { BODEGA:'En bodega', RUTA:'En ruta', ENTREGADO:'Entregado conforme', RECHAZADO:'Rechazado',  NORMAL:'Normal', PRECAUCION:'Desviación', DESVIACION:'Desviación', ALERTA_CRITICA:'Crítica', CADENA_ROTA:'Riesgo de pérdida', RUPTURA_CADENA:'Riesgo de pérdida', SIN_DATOS:'Sin datos', SIN_MONITOREO:'Sin monitoreo', ABIERTA:'Abiertas (pendientes y en atención)', PENDIENTE:'Pendiente', EN_ATENCION:'En atención', RESUELTA:'Resuelta', ACTIVO:'Activo', INACTIVO:'Inactivo', MANTENIMIENTO:'Mantenimiento', ACTIVA:'Activa', RECUPERADA:'Recuperada', LEGACY:'Heredado', CRITICA:'Crítica', RIESGO_PERDIDA:'Riesgo de pérdida' };
export function Status({ value }) {
  const tone = ['NORMAL','RESUELTA','RECUPERADA','ACTIVO','ENTREGADO'].includes(value) ? 'green' : ['ALERTA_CRITICA','CADENA_ROTA','RUPTURA_CADENA','RIESGO_PERDIDA','CRITICA','ACTIVA','RECHAZADO'].includes(value) ? 'red' : ['PRECAUCION','DESVIACION','PENDIENTE','EN_ATENCION','MANTENIMIENTO','RUTA'].includes(value) ? 'amber' : 'gray';
  return <span className={'status '+tone}>{labels[value] || value || '—'}</span>;
}
export function Message({ error, success }) {
  return <>{error && <p role="alert" className="notice error">{error}</p>}{success && <p role="status" className="notice success">{success}</p>}</>;
}
export function PageTitle({ title, description, children }) {
  return <div className="page-title"><div><p className="eyebrow">Control de cadena de frío</p><h1>{title}</h1><p>{description}</p></div>{children}</div>;
}
export function useQuery(path, params = {}, interval = 0) {
  const [data,setData] = useState(null), [error,setError] = useState(''), [loading,setLoading] = useState(true), [version,setVersion] = useState(0);
  const key = JSON.stringify(params);
  useEffect(() => {
    if (!path) { setData(null); setLoading(false); setError(''); return; }
    let active = true, busy = false;
    const controller = new AbortController();
    setData(null); setError(''); setLoading(true);
    async function load() {
      if (busy) return;
      busy = true;
      try { const response = await api.get(path,{params:JSON.parse(key),signal:controller.signal}); if(active){setData(response.data);setError('');} }
      catch(e){if(active)setError(errorMessage(e));}
      finally{busy=false;if(active)setLoading(false);}
    }
    load();
    const timer = interval ? setInterval(load, interval) : null;
    return () => {active=false;controller.abort();if(timer)clearInterval(timer);};
  },[path,key,version,interval]);
  return {data,error,loading,reload:()=>setVersion(v=>v+1)};
}
export function useCatalog(path, enabled = true) {
  const [rows,setRows]=useState([]), [error,setError]=useState(''), [loading,setLoading]=useState(true), [version,setVersion]=useState(0);
  useEffect(()=>{
    if(!enabled){setRows([]);setError('');setLoading(false);return;}
    const controller=new AbortController();let active=true;
    setLoading(true);
    listAll(path,{},controller.signal).then(r=>{if(active){setRows(r);setError('');}}).catch(e=>{if(active)setError(errorMessage(e));}).finally(()=>{if(active)setLoading(false);});
    return()=>{active=false;controller.abort();};
  },[path,enabled,version]);
  return {rows,error,loading,reload:()=>setVersion(v=>v+1)};
}
export function Table({ columns, rows, loading, empty='No hay registros para mostrar.' }) {
  return <div className="table-wrap"><table><thead><tr>{columns.map(c=><th key={c.label} scope="col">{c.label}</th>)}</tr></thead><tbody>
    {rows.map(row=><tr key={row.id}>{columns.map(c=><td key={c.label}>{c.render ? c.render(row) : (row[c.key] ?? '—')}</td>)}</tr>)}
    {!rows.length && <tr><td colSpan={columns.length} className="empty">{loading?'Cargando registros…':empty}</td></tr>}
  </tbody></table></div>;
}
export function Pagination({ data, page, setPage, pageSize=10 }) {
  return <div className="pagination"><span>{data?.count ?? '—'} registros · Página {page}{data && ' de '+Math.max(1,Math.ceil(data.count/pageSize))}</span><button className="secondary" disabled={!data?.previous} onClick={()=>setPage(page-1)}>Anterior</button><button className="secondary" disabled={!data?.next} onClick={()=>setPage(page+1)}>Siguiente</button></div>;
}
export function Field({label, children}) {
  const dateInput = children?.type === 'input' && children.props.type === 'datetime-local';
  return <label className="field"><span>{label}{dateInput ? ' · hora de Chile' : ''}</span>
    {dateInput ? React.cloneElement(children, {onChange:e=>{
      const v=e.target.value;
      e.target.setCustomValidity(v && !iso(v) ? 'Esta hora no existe en Santiago por el cambio de horario.' : '');
      children.props.onChange?.(e);
    }}) : children}</label>;
}
export function Select({ options, value, onChange, placeholder='Seleccione…', ...props }) {
  return <select value={value ?? ''} onChange={e=>onChange(e.target.value)} {...props}><option value="">{placeholder}</option>{options.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select>;
}
export const options = (rows, label = r=>r.code || r.name || r.username) => rows.map(r=>({value:r.id,label:label(r)}));
export function useMutation(reload) {
  const [busy,setBusy]=useState(false), [error,setError]=useState(''), [success,setSuccess]=useState('');
  async function run(fn, message='Cambios guardados correctamente.') {
    if(busy)return false;
    setBusy(true);setError('');setSuccess('');
    try{await fn();setSuccess(message);reload?.();return true;}
    catch(e){setError(errorMessage(e));return false;}
    finally{setBusy(false);}
  }
  return {busy,error,success,run,reset:()=>{setError('');setSuccess('');}};
}
