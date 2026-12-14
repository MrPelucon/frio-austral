export function hasAny(user, codes) {
  return Boolean(user && (!codes.length || codes.some(code => user.permissions?.includes('accounts.' + code))));
}
export const navigation = [
  { id: 'dashboard', label: 'Dashboard', icon: '▦', permissions: ['view_fleet'] },
  { id: 'monitor', label: 'Monitoreo', icon: '◉', permissions: ['view_own_routes', 'view_all_routes', 'view_fleet', 'manage_monitoring'] },
  { id: 'trucks', label: 'Camiones', icon: '▰', permissions: ['view_fleet', 'view_all_routes', 'manage_fleet', 'manage_monitoring'] },
  { id: 'branches', label: 'Sedes', icon: '⌂', permissions: ['manage_fleet'] },
  { id: 'drivers', label: 'Choferes', icon: '♙', permissions: ['manage_fleet', 'view_all_routes', 'view_own_routes'] },
  { id: 'routes', label: 'Rutas', icon: '↗', permissions: ['view_all_routes', 'view_own_routes', 'manage_fleet'] },
  { id: 'sensors', label: 'Sensores', icon: '◌', permissions: ['manage_monitoring'] },
  { id: 'assignments', label: 'Asignaciones', icon: '⇄', permissions: ['manage_monitoring'] },
  { id: 'readings', label: 'Lecturas', icon: '≋', permissions: ['view_all_routes', 'view_own_routes', 'register_readings'] },
  { id: 'alerts', label: 'Alertas', icon: '!', permissions: ['view_all_routes', 'view_own_routes', 'view_fleet'] },
  { id: 'incidents', label: 'Incidencias', icon: '⚑', permissions: ['view_all_routes', 'view_own_routes'] },
  { id: 'users', label: 'Usuarios', icon: '♙', permissions: ['manage_access'] },
  { id: 'pedidos', label: 'Pedidos y productos', icon: '▤', permissions: ['view_all_routes', 'view_own_routes'] },
  { id: 'roles', label: 'Roles y permisos', icon: '⚿', permissions: ['manage_access'] },
];
export function availablePages(user) {
  return navigation.filter(page => hasAny(user, page.permissions));
}
