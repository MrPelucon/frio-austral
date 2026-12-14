import React from 'react';

const areas = [
  {title: 'Flota y rutas', tone: 'fleet', codes: ['view_fleet', 'manage_fleet', 'view_all_routes', 'view_own_routes', 'operate_own_routes']},
  {title: 'Monitoreo', tone: 'monitor', codes: ['manage_monitoring', 'register_readings']},
  {title: 'Incidencias', tone: 'incident', codes: ['manage_incidents', 'add_incident_action', 'request_assistance']},
  {title: 'Administración', tone: 'admin', codes: ['manage_access']},
];

const roleNames = new Map([
  ['administrador', 'Administrador'], ['encargado_operaciones', 'Encargado de operaciones'],
  ['operador_logistico', 'Operador logístico'], ['conductor', 'Conductor'], ['gerente', 'Gerente'],
]);
export const roleName = name => roleNames.get(name) ?? name;

function groupPermissions(permissions) {
  const remaining = new Map(permissions.map(p => [p.codename, p]));
  const groups = [];
  for (const area of areas) {
    const items = area.codes.filter(code => remaining.has(code)).map(code => remaining.get(code));
    if (items.length) groups.push({...area, items});
    for (const item of items) remaining.delete(item.codename);
  }
  if (remaining.size) groups.push({title: 'Otros permisos', tone: 'other', items: [...remaining.values()]});
  return groups;
}

function AreaLabel({area}) {
  return <span className={'area-label area-' + area.tone}>{area.title}</span>;
}

export function PermissionSummary({codes, catalog, role}) {
  if (!codes.length) return <span className="muted">Sin permisos asignados</span>;
  const groups = groupPermissions(codes.map(code => catalog.get(code) ?? {
    codename: code, name: code.replaceAll('_', ' '),
  }));
  const count = codes.length === 1 ? '1 permiso' : codes.length + ' permisos';
  return <details className="permission-details">
    <summary aria-label={count + ' de ' + role}>
      <span className="permission-count">{count}</span>
      <span className="area-tags">{groups.map(area => <AreaLabel key={area.tone} area={area}/>)}</span>
    </summary>
    <div className="permission-breakdown">{groups.map(area =>
      <div key={area.tone}><strong>{area.title}</strong>
        <ul>{area.items.map(p => <li key={p.codename}>{p.name}</li>)}</ul>
      </div>
    )}</div>
  </details>;
}

export function PermissionChoices({catalog, selected, onToggle}) {
  const groups = groupPermissions(catalog.filter(p => p.delegable));
  return <section aria-labelledby="permission-heading" className="access-form-section">
    <div className="access-section-heading">
      <h2 id="permission-heading">Permisos del rol</h2>
      <span aria-live="polite">{selected.length === 1 ? '1 seleccionado' : selected.length + ' seleccionados'}</span>
    </div>
    <div className="permission-groups">{groups.map(area =>
      <fieldset key={area.tone} className="permission-group">
        <legend><AreaLabel area={area}/></legend>
        {area.items.map(p => <label className="permission-choice" key={p.codename}>
          <input type="checkbox" checked={selected.includes(p.codename)} onChange={() => onToggle(p.codename)}/>
          <span>{p.name}</span>
        </label>)}
      </fieldset>
    )}</div>
  </section>;
}
