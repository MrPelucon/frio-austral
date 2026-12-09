import React,{useEffect,useState} from 'react';
import {AuthProvider,useAuth} from './auth/AuthContext.jsx';
import {availablePages,navigation} from './auth/access.js';
import ProtectedRoute from './auth/ProtectedRoute.jsx';
import Login from './pages/Login.jsx';
import Dashboard from './pages/Dashboard.jsx';
import CatalogPage from './pages/CatalogPage.jsx';
import Monitor from './pages/Monitor.jsx';
import History from './pages/History.jsx';
import Incidents from './pages/Incidents.jsx';
import AccessPage from './pages/AccessPage.jsx';
import {errorMessage,sessionGeneration} from './api/client.js';
import NotificationCenter from './notifications/NotificationCenter.jsx';
import {Message} from './components/ui.jsx';
import {parsePageLocation} from './dashboardLinks.js';

function Shell(){
  const {user,loading,signOut,profileError,can}=useAuth();
  const [hash,setHash]=useState(()=>location.hash.slice(1)),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  useEffect(()=>{const handler=()=>{setHash(location.hash.slice(1));setError('');};window.addEventListener('hashchange',handler);return()=>window.removeEventListener('hashchange',handler);},[]);
  if(loading)return <main className="loading-screen">❄ Restaurando sesión…</main>;
  if(!user)return <Login/>;
  const {page:pageId,filters}=parsePageLocation(hash);
  const pages=availablePages(user), page=navigation.find(p=>p.id===pageId)||pages[0];
  async function exit(){setBusy(true);setError('');try{await signOut();location.hash='';}catch(e){setError('No se pudo cerrar la sesión en el servidor. '+errorMessage(e));}finally{setBusy(false);}}
  function content(){
    if(!page)return <section className="panel">No tiene permisos operacionales asignados.</section>;
    if(page.id==='dashboard')return <Dashboard/>;
    if(page.id==='monitor')return <Monitor initialTruck={filters.truck}/>;
    if(page.id==='incidents')return <Incidents initialFilters={filters}/>;
    if(['readings','alerts'].includes(page.id))return <History type={page.id} initialFilters={filters}/>;
    if(['users','roles'].includes(page.id))return <AccessPage type={page.id}/>;
    return <CatalogPage type={page.id} initialFilters={filters}/>;
  }
  return <div className="app-shell"><header className="site-header"><a className="brand" href={'#'+(pages[0]?.id||'')}>❄ FRÍO-AUSTRAL <span>TRACK</span></a><span className="header-context">CENTRO DE CONTROL TÉRMICO</span><div className="header-user">{can("view_fleet","view_all_routes","view_own_routes")&&<NotificationCenter key={user.id+":"+sessionGeneration()+":"+user.permissions.join(",")} userId={user.id}/>}<span className="header-identity">{user.first_name||user.username}<small>{user.roles.join(' · ')||'Sin rol'}</small></span><button className="header-button" disabled={busy} onClick={exit}>Cerrar sesión</button></div></header><aside className="sidebar"><p>OPERACIONES</p><nav>{pages.map(p=><a key={p.id} href={'#'+p.id} className={page?.id===p.id?'selected':''} aria-current={page?.id===p.id?'page':undefined}><span aria-hidden="true">{p.icon}</span>{p.label}</a>)}</nav><div className="sidebar-foot">Frío-Austral S.A.<br/>Entorno de evaluación</div></aside><main className={'workspace '+(page?.id==='dashboard'?'dashboard-workspace':'')}><Message error={error || profileError}/>{page?<ProtectedRoute permissions={page.permissions}><React.Fragment key={page.id+'?'+JSON.stringify(filters)}>{content()}</React.Fragment></ProtectedRoute>:content()}</main></div>;
}
export default function App(){return <AuthProvider><Shell/></AuthProvider>;}
