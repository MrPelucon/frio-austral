import React, {useState} from 'react';
import {api, errorMessage} from '../api/client.js';
import {Field, Message, PageTitle, useQuery} from '../components/ui.jsx';
import {useAuth} from '../auth/AuthContext.jsx';

export default function Security() {
  const {user, signOut} = useAuth();
  const status = useQuery('/api/auth/mfa/');
  const [password, setPassword] = useState('');
  const [secret, setSecret] = useState('');
  const [code, setCode] = useState('');
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const step = secret ? 'confirm' : 'start';
      const {data} = await api.post('/api/auth/mfa/', {step, password, code});
      if (step === 'start') setSecret(data.secret);
      else {
        setPassword(''); setSecret(''); setCode(''); setDone(true);
        await signOut();
      }
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }
  return <><PageTitle title="Seguridad de mi cuenta" description={user.username}/>
    <section className="panel security-panel"><h2>Autenticación de dos factores (MFA)</h2>
      <Message error={error || status.error}/>
      {status.loading ? <p>Consultando estado…</p> : (done || status.data?.enabled) ? <p role="status">MFA activo. Tu cuenta solicita un código además de la contraseña.</p> : status.data && <form onSubmit={submit}>
        <Field label="Contraseña actual"><input required type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)}/></Field>
        {secret && <><p>En tu aplicación autenticadora, agrega una cuenta de tipo temporal con esta clave. Ingresa el código de seis dígitos para confirmar.</p><code className="enrollment-key">{secret}</code>
          <Field label="Código del autenticador"><input required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value)}/></Field><p>Al confirmar, vuelve a ingresar con el siguiente código disponible.</p></>}
        <button className="primary" disabled={busy}>{secret ? 'Confirmar y activar MFA' : 'Configurar MFA'}</button>
      </form>}
    </section></>;
}
