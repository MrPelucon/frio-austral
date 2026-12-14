const zone = 'America/Santiago';
const fmt = new Intl.DateTimeFormat('en-GB', {timeZone:zone, year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hourCycle:'h23'});
const parts = date => Object.fromEntries(fmt.formatToParts(date).map(p=>[p.type,p.value]));

export function localDateTime(date = new Date()) {
  const p = parts(date);
  return p.year+'-'+p.month+'-'+p.day+'T'+p.hour+':'+p.minute;
}
export const today = () => localDateTime().slice(0,10);

export function dateText(value) {
  if (!value) return '—';
  const plain = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if (plain) return plain[3]+'/'+plain[2]+'/'+plain[1];
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return '—';
  const p = parts(date);
  return p.day+'/'+p.month+'/'+p.year+' '+p.hour+':'+p.minute;
}

// Los controles datetime-local representan la hora de Santiago incluso en equipos de otra zona.
export function iso(value) {
  if (!value) return null;
  const target = Date.parse(value+'Z');
  if (!Number.isFinite(target)) return null;
  const offsets = [-12,12].map(hours => {
    const sample = target + hours*3600000;
    return Date.parse(localDateTime(new Date(sample))+'Z') - sample;
  });
  for (const offset of new Set(offsets)) {
    const instant = new Date(target - offset);
    if (localDateTime(instant) === value) return instant.toISOString();
  }
  return null;
}
