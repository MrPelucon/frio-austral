import React, {useState} from 'react';
import {useAuth} from '../auth/AuthContext.jsx';
import {Message, PageTitle, Pagination, Status, Table, useQuery} from '../components/ui.jsx';
import {monitorHref} from '../fleetSelection.js';

export default function Drivers() {
  const [page, setPage] = useState(1);
  const {can} = useAuth();
  const q = useQuery('/api/v1/drivers/', {page});
  const columns = [{label:'Nombre', key:'name'}, {label:'Usuario', key:'username'},
    {label:'Correo', render:d=>d.email || 'Sin registrar'}, {label:'Estado', render:d=><Status value={d.is_active?'ACTIVO':'INACTIVO'}/>},
    {label:'Camión y ruta', render:d=>d.assignments.length ? d.assignments.map(a=><div key={a.route}><a href={monitorHref(a.truck_id)}>{a.truck} · {a.route}</a></div>) : 'Sin asignación vigente'}];
  if (can('manage_access')) columns.push({label:'Acción', render:d=><a href={'#users?editar='+d.id}>Editar datos</a>});
  return <><PageTitle title="Choferes" description="Datos de contacto, vehículos y rutas asignadas."/><Message error={q.error}/>
    <section className="panel"><Table rows={q.data?.results || []} columns={columns} loading={q.loading}/><Pagination page={page} setPage={setPage} data={q.data}/></section></>;
}
