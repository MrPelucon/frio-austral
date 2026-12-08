// Solo identificadores de avisos en almacenamiento local, nunca JWT ni mensajes.
export const emptyState = () => ({read:[],announced:[]});

export function restoreState(raw) {
  try {
    const saved = JSON.parse(raw);
    const ids = value => Array.isArray(value) ? [...new Set(value.filter(id=>typeof id==='string'))] : [];
    return {read:ids(saved?.read),announced:ids(saved?.announced)};
  } catch { return emptyState(); }
}

export function reconcileNotifications(items, previous) {
  const ids = new Set(items.map(item=>item.id));
  const read = previous.read.filter(id=>ids.has(id));
  const announced = previous.announced.filter(id=>ids.has(id));
  const seen = new Set(announced), readSet = new Set(read);
  const fresh = items.filter(item=>item.severity==='critical'&&!seen.has(item.id)&&!readSet.has(item.id));
  return {read,announced:[...announced,...fresh.map(item=>item.id)],fresh:fresh.map(item=>item.id)};
}

export function markRead(state, ids) {
  return {...state,read:[...new Set([...state.read,...ids])]};
}

export function notificationHref(item) {
  const truck = String(item.truck);
  if (!/^[1-9]\d*$/.test(truck)) return item.destination==='alerts'?'#alerts?status=ACTIVA':'#monitor';
  return item.destination==='alerts'
    ? '#alerts?status=ACTIVA&truck='+truck
    : '#monitor?truck='+truck;
}
