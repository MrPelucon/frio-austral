import React,{useState} from 'react';
import {useAuth} from '../auth/AuthContext.jsx';
import {errorMessage} from '../api/client.js';
import {Field,Message} from '../components/ui.jsx';
export default function Login(){
  const {signIn,notice}=useAuth();const [username,setUsername]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
  async function submit(e){e.preventDefault();setBusy(true);setError('');try{await signIn({username,password});}catch(err){setError(errorMessage(err));}finally{setBusy(false);setPassword('');}}
  return <main className="login-layout"><section className="login-brand"><div className="brand-mark">❄</div><p className="eyebrow">Distribuidora Alimenticia Frío-Austral</p><h1>Frío-Austral <span>Track</span></h1><p>Monitoreo térmico y trazabilidad de la cadena de frío.</p><div className="login-rule">−22 °C a −18 °C <small>Rango normal de conservación</small></div></section><section className="login-card"><p className="eyebrow">Acceso seguro</p><h2>Iniciar sesión</h2><p>Utilice su cuenta asignada para acceder al sistema.</p><Message error={error || notice}/><form onSubmit={submit}><Field label="Usuario"><input autoComplete="username" required maxLength={150} value={username} onChange={e=>setUsername(e.target.value)}/></Field><Field label="Contraseña"><input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></Field><button disabled={busy} className="primary wide">{busy?'Ingresando…':'Ingresar'}</button></form><small>Acceso según permisos · Sesión JWT</small></section></main>;
}
