import React, {useState} from 'react';
import FormModal from '../components/FormModal.jsx';
import {api} from '../api/client.js';
import {Field, Message, PageTitle, Pagination, Status, Table, useCatalog, useMutation, useQuery} from '../components/ui.jsx';
import {PermissionChoices, PermissionSummary, roleName} from '../components/RolePermissions.jsx';
import './access.css';

const userFields = [
  ['username', 'Usuario'], ['first_name', 'Nombre'], ['last_name', 'Apellido'],
  ['email', 'Correo'], ['password', 'Contraseña'],
];

function RowAction({row, type}) {
  return row.editable
    ? <a className="button secondary access-edit" href={'#' + type + '?editar=' + row.id}
        aria-label={'Editar ' + (type === 'roles' ? roleName(row.name) : row.username)}>Editar</a>
    : <span className="protected-role"><span className="lock-icon" aria-hidden="true"/>Protegido</span>;
}

function RoleList({rows, loading, permissions}) {
  const catalog = new Map(permissions.map(p => [p.codename, p]));
  return <div className="role-list">
    <div className="role-row role-columns" aria-hidden="true"><span>Rol</span><span>Permisos asignados</span><span>Acción</span></div>
    {rows.length ? <ul>{rows.map(role =>
      <li className="role-row" key={role.id}>
        <h2>{roleName(role.name)}</h2>
        <PermissionSummary codes={role.permissions} catalog={catalog} role={roleName(role.name)}/>
        <div className="role-action"><RowAction type="roles" row={role}/></div>
      </li>
    )}</ul> : <p className="empty">{loading ? 'Cargando roles…' : 'No hay roles para mostrar.'}</p>}
  </div>;
}

function AccessForm({type, record, permissions, roles, cancel, saved, mutation}) {
  const isRole = type === 'roles';
  const [form, setForm] = useState(() => isRole
    ? {name: record?.name ?? '', permissions: record?.permissions ?? []}
    : {username: '', first_name: record?.first_name ?? '', last_name: record?.last_name ?? '', email: record?.email ?? '', password: '', role_ids: record?.role_ids ?? [], is_active: record?.is_active ?? true});
  const set = (key, value) => setForm(current => ({...current, [key]: value}));
  function toggle(key, value) {
    setForm(current => ({...current, [key]: current[key].includes(value)
      ? current[key].filter(item => item !== value) : [...current[key], value]}));
  }
  async function submit(event) {
    event.preventDefault();
    const path = '/api/auth/' + type + '/';
    let payload = form;
    if (!isRole) {
      const {is_active, ...newUser} = form;
      payload = record ? {role_ids: form.role_ids, is_active, first_name: form.first_name, last_name: form.last_name, email: form.email} : newUser;
    }
    if (await mutation.run(() => record ? api.patch(path + record.id + '/', payload) : api.post(path, payload))) saved();
  }
  return <form className="panel access-form" onSubmit={submit}>
    <Message error={mutation.error}/>
    <fieldset disabled={mutation.busy} className="access-form-body">
      {isRole ? <>
        <Field label="Nombre del rol"><input required maxLength={150} value={form.name} onChange={e => set('name', e.target.value)}/></Field>
        <PermissionChoices catalog={permissions} selected={form.permissions} onToggle={code => toggle('permissions', code)}/>
      </> : <>
        {record && <label className="permission-choice"><input type="checkbox" checked={form.is_active} onChange={e => set('is_active', e.target.checked)}/>Usuario activo</label>}
          <div className="user-fields">{userFields.filter(([key]) => !record || !['username', 'password'].includes(key)).map(([key, label]) =>
            <Field key={key} label={label}><input required={key === 'username' || key === 'password'}
              type={key === 'password' ? 'password' : key === 'email' ? 'email' : 'text'}
              autoComplete={key === 'password' ? 'new-password' : 'off'} value={form[key]} onChange={e => set(key, e.target.value)}/></Field>
          )}</div>
        <fieldset className="user-role-choices permission-group"><legend>Roles operacionales</legend>
          {roles.filter(r => r.editable).map(r => <label key={r.id} className="permission-choice">
            <input type="checkbox" checked={form.role_ids.includes(r.id)} onChange={() => toggle('role_ids', r.id)}/>{roleName(r.name)}
          </label>)}
        </fieldset>
      </>}
    </fieldset>
    <div className="access-form-actions">
      <button type="button" className="secondary" disabled={mutation.busy} onClick={cancel}>Cancelar</button>
      <button className="primary" disabled={mutation.busy}>{mutation.busy ? 'Guardando…' : 'Guardar cambios'}</button>
    </div>
  </form>;
}

function AccessEditor({type, editor, choices, roles, goBack, saved}) {
  const isRole = type === 'roles';
  const creating = editor === 'nuevo';
  const detail = useQuery(creating ? null : '/api/auth/' + type + '/' + editor + '/');
  const catalog = isRole ? choices : roles;
  const loading = catalog.loading || (!creating && detail.loading);
  const error = catalog.error || detail.error;
  const protectedRecord = !creating && detail.data && !detail.data.editable;
  const name = isRole ? roleName(detail.data?.name) : detail.data?.username;
  const mutation = useMutation();
  return <FormModal title={(creating ? 'Crear ' : 'Editar ') + (isRole ? 'rol' : 'usuario')}
    description={creating ? (isRole ? 'Elige los permisos del nuevo rol.' : 'Completa los datos y asigna los roles del usuario.') : name}
    onClose={goBack} busy={mutation.busy} wide={isRole}>
    <Message error={error || (protectedRecord ? 'Este registro está protegido.' : '')}/>
    {error && <button className="secondary" onClick={() => {detail.reload(); catalog.reload();}}>Reintentar</button>}
    {loading && <p role="status">Cargando formulario…</p>}
    {!loading && !error && !protectedRecord && (creating || detail.data) &&
      <AccessForm type={type} record={detail.data} permissions={choices.data ?? []} roles={roles.rows} cancel={goBack} saved={saved} mutation={mutation}/>}
  </FormModal>;
}

export default function AccessPage({type, editor, goBack}) {
  const isRole = type === 'roles';
  const [page, setPage] = useState(1);
  const [notice, setNotice] = useState('');
  const list = useQuery('/api/auth/' + type + '/', {page});
  const roles = useCatalog('/api/auth/roles/', !isRole && Boolean(editor));
  const permissions = useQuery(isRole ? '/api/auth/permissions/' : null);
  const rows = list.data?.results ?? [];
  const editorHash = location.hash;
  function saved() {
    list.reload();
    setNotice(isRole ? 'Rol guardado correctamente.' : 'Usuario guardado correctamente.');
    if (location.hash === editorHash) goBack();
  }
  const userColumns = [
    {label: 'Usuario', key: 'username'},
    {label: 'Nombre', render: r => [r.first_name, r.last_name].filter(Boolean).join(' ')},
    {label: 'Roles', render: r => r.roles.map(roleName).join(', ')},
    {label: 'Estado', render: r => <Status value={r.is_active ? 'ACTIVO' : 'INACTIVO'}/>},
    {label: 'Acción', render: r => <RowAction row={r} type={type}/>},
  ];
  return <>
    <PageTitle title={isRole ? 'Roles y permisos' : 'Usuarios'}
      description={isRole ? 'Consulta qué puede hacer cada rol y ajusta sus permisos.' : 'Administra las cuentas y sus roles de acceso.'}>
      <a className="primary button" href={'#' + type + '?nuevo=1'}>+ {isRole ? 'Nuevo rol' : 'Nuevo usuario'}</a>
    </PageTitle>
    <Message error={list.error || permissions.error} success={notice}/>
    <section className={'panel ' + (isRole ? 'role-list-panel' : 'user-list-panel')}>
      {isRole ? <RoleList rows={rows} loading={list.loading} permissions={permissions.data ?? []}/>
        : <Table rows={rows} columns={userColumns} loading={list.loading}/>}
      <Pagination data={list.data} page={page} setPage={setPage}/>
    </section>
    {editor && <AccessEditor key={editor} type={type} editor={editor} choices={permissions} roles={roles} goBack={goBack} saved={saved}/>}
  </>;
}
