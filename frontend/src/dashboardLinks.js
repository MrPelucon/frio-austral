// Los accesos rápidos comparten los filtros reales de cada listado.
export const dashboardCards = [
  {label:'Flota activa', key:'vehicles_total', page:'trucks', filter:{is_active:'true'}, tone:'fleet', permissions:['view_fleet']},
  {label:'Vehículos sin monitoreo', key:'vehicles_unmonitored', page:'trucks', filter:{is_active:'true',monitoring:'missing'}, tone:'unmonitored', permissions:['view_fleet']},
  {label:'Alertas activas', key:'active_alerts', page:'alerts', filter:{status:'ACTIVA'}, tone:'alerts', permissions:['view_fleet','view_all_routes','view_own_routes']},
  {label:'Incidencias abiertas', key:'active_incidents', page:'incidents', filter:{status:'ABIERTA'}, tone:'open', permissions:['view_all_routes','view_own_routes']},
  {label:'Incidencias resueltas', key:'resolved_incidents', page:'incidents', filter:{status:'RESUELTA'}, tone:'resolved', permissions:['view_all_routes','view_own_routes']},
];

export function cardHref(card) {
  return '#' + card.page + '?' + new URLSearchParams(card.filter).toString();
}

export function parsePageLocation(hash) {
  const [page, query = ''] = hash.replace(/^#/, '').split('?');
  const params = new URLSearchParams(query);
  const filters = {};
  if (page === 'readings' && params.get('registrar') === '1') filters.registrar='1';
  if (page === 'readings' && /^[1-9]\d*$/.test(params.get('sensor')||'')) filters.sensor=params.get('sensor');
  if (page === 'trucks' && ['BODEGA','RUTA','ENTREGADO','RECHAZADO'].includes(params.get('status'))) filters.status=params.get('status');
  if (page === 'trucks' && /^[1-9]\d*$/.test(params.get('branch')||'')) filters.branch=params.get('branch');
  if (page === 'trucks' && ['true','false'].includes(params.get('is_active'))) {
    filters.is_active = params.get('is_active');
  }
  if (page === 'trucks' && params.get('monitoring') === 'missing') {
    filters.is_active = 'true';
    filters.monitoring = 'missing';
  }
  if (page === 'alerts' && ['ACTIVA','RECUPERADA','LEGACY','ALERTA_CRITICA','RUPTURA_CADENA'].includes(params.get('status'))) {
    filters.status = params.get('status');
  }
  if (['dashboard','alerts','monitor','incidents'].includes(page) && /^[1-9]\d*$/.test(params.get('truck')||'')) {
    filters.truck=params.get('truck');
  }
  if (page === 'incidents' && ['ABIERTA','PENDIENTE','EN_ATENCION','RESUELTA'].includes(params.get('status'))) {
    filters.status = params.get('status');
  }
  // Compatibilidad con enlaces de ficha de la entrega anterior.
  return { page:page==='dashboard'&&filters.truck?'monitor':page, filters };
}
