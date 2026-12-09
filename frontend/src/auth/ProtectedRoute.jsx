import React from 'react';
import { useAuth } from './AuthContext.jsx';
export default function ProtectedRoute({ permissions, children }) {
  const { user, can } = useAuth();
  if (!user || !can(...permissions)) return <section className="panel"><h2>Acceso restringido</h2><p>Su perfil no dispone de los permisos requeridos.</p></section>;
  return children;
}
