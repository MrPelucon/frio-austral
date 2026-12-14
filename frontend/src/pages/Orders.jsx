import React, {useEffect, useState} from 'react';
import {api} from '../api/client.js';
import {useAuth} from '../auth/AuthContext.jsx';
import {Field, Message, PageTitle, Pagination, Select, Table, useCatalog, useMutation, useQuery} from '../components/ui.jsx';

function OrderForm({catalog, onCancel, onSaved}) {
  const routes = useCatalog('/api/v1/orders/routes/');
  const save = useMutation();
  const [form, setForm] = useState({route:'', client:'', address:''});
  const set = (key,value) => setForm(current => ({...current, [key]:value}));
  async function submit(event) {
    event.preventDefault();
    let id;
    const ok = await save.run(async () => {
      const {data} = await api.post('/api/v1/orders/', form);
      id = data.id;
    });
    if (ok) onSaved(id);
  }
  return <section className="panel"><h2>Registrar pedido</h2>
    <Message error={routes.error || save.error}/>
    <form className="form-grid" onSubmit={submit}>
      <Field label="Ruta y camión"><Select required value={form.route} onChange={v=>set('route',v)}
        options={routes.rows.map(r=>({value:r.id,label:r.code+' · '+r.truck_code}))}/></Field>
      <Field label="Cliente"><input required maxLength={130} value={form.client} onChange={e=>set('client',e.target.value)}/></Field>
      <Field label="Dirección de entrega"><input required maxLength={220} value={form.address} onChange={e=>set('address',e.target.value)}/></Field>
      {catalog.map(p=><Field key={p.code} label={p.name+' (kg)'}><input type="number" min="0" max="10000" step="1" placeholder="0"
        value={form['kg_'+p.code] || ''} onChange={e=>set('kg_'+p.code,e.target.value)}/></Field>)}
      <div className="form-footer"><span>Indica los kilos de al menos un producto.</span>
        <div className="row-actions"><button className="secondary" type="button" disabled={save.busy} onClick={onCancel}>Cancelar</button>
        <button className="primary" disabled={save.busy || routes.loading || !routes.rows.length}>Guardar pedido</button></div></div>
    </form>
  </section>;
}

export default function Orders() {
  const {can} = useAuth();
  const [page,setPage] = useState(1);
  const [creating,setCreating] = useState(false);
  const [notice,setNotice] = useState('');
  const q = useQuery('/api/v1/orders/', {page});
  useEffect(()=>{
    if (!creating) return;
    const close = e=>{e.preventDefault(); setCreating(false);};
    window.addEventListener('frio-back', close);
    return ()=>window.removeEventListener('frio-back', close);
  }, [creating]);
  function saved(id) {
    setCreating(false);
    setNotice('Pedido #'+id+' registrado.');
    setPage(1);
    q.reload();
  }
  const catalog = q.data?.catalog || [];
  return <><PageTitle title="Pedidos y productos" description="Consulta la carga y los destinatarios de tus rutas.">
    {can('manage_fleet') && !creating && <button className="primary" disabled={!catalog.length} onClick={()=>{setNotice('');setCreating(true);}}>Registrar pedido</button>}
    </PageTitle><Message error={q.error} success={notice}/>
    {creating && can('manage_fleet') && <OrderForm catalog={catalog} onSaved={saved} onCancel={()=>setCreating(false)}/>}
    <section className="panel"><h2>Catálogo de despacho</h2><ul>{catalog.map(p=><li key={p.code}>{p.name} ({p.code}) · por kilogramo</li>)}</ul></section>
    <section className="panel"><h2>Pedidos de tus rutas</h2>
      <Table loading={q.loading} rows={q.data?.results || []} empty="Sin pedidos registrados en tus rutas." columns={[
        {label:'Pedido',render:r=>'#'+r.id},{label:'Cliente',key:'client'},{label:'Destino',key:'address'},
        {label:'Ruta y camión',render:r=>r.route+' · '+r.truck},
        {label:'Productos y kilos',render:r=>r.products.length ? r.products.map(p=><div key={p.name}>{p.name} · {p.kg} kg</div>) : r.description || 'Sin detalle de productos'},
        {label:'Estado',key:'state'}
      ]}/><Pagination data={q.data} page={page} setPage={setPage}/>
    </section></>;
}
