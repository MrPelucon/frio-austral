// Selección por ID estable: nunca por índice del listado.
export function positionOf(vehicle) {
  const lat=vehicle?.latitude, lon=vehicle?.longitude;
  return Number.isFinite(lat)&&Number.isFinite(lon)&&Math.abs(lat)<=90&&Math.abs(lon)<=180
    ?[lat,lon]:null;
}
export function findVehicle(fleet, id) {
  return id==null||id===''?null:fleet.find(row=>String(row.id)===String(id))||null;
}
export function visibleVehicles(fleet, selectedId) {
  if(selectedId==null||selectedId==='')return fleet;
  const selected=findVehicle(fleet,selectedId);
  return selected?[selected]:[];
}

export function monitorHref(id) {
  const value=String(id);
  return /^[1-9]\d*$/.test(value)?'#monitor?truck='+value:'#monitor';
}

// Una respuesta antigua o de otro camión nunca alimenta el mapa o la ficha.
export function monitorSnapshot(data, id, error='') {
  if(error||!data?.vehicle||String(data.truck)!==String(id)||String(data.vehicle.id)!==String(id))return null;
  return {...data.vehicle,thermal_state:data.thermal_state,temperature_c:data.temperature_c,
    recorded_at:data.recorded_at,monitoring_ok:data.vehicle.is_active===true&&data.monitoring_detail==null};
}
