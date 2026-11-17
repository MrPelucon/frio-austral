(() => {
  const pins = document.querySelectorAll('.fleet-pin');
  const info = document.getElementById('map-info');
  // Django entrega coordenadas numéricas en data-attributes; así VS Code no confunde las etiquetas con CSS.
  pins.forEach(pin => {
    const top = Number(pin.dataset.top);
    const left = Number(pin.dataset.left);
    if (Number.isFinite(top) && Number.isFinite(left)) {
      pin.style.top = `${top}%`;
      pin.style.left = `${left}%`;
    }
  });
  pins.forEach(pin => pin.addEventListener('click', () => {
    pins.forEach(p => p.classList.remove('selected'));
    pin.classList.add('selected');
    info.replaceChildren();
    const title = document.createElement('strong');
    title.textContent = `${pin.dataset.code} · ${pin.dataset.plate}`;
    const city = document.createElement('span');
    city.textContent = pin.dataset.city;
    const temp = document.createElement('small');
    temp.textContent = `Última lectura: ${pin.dataset.temp} °C (datos demo)`;
    info.append(title, city, temp);
  }));
  document.querySelectorAll('.filter').forEach(button => button.addEventListener('click', () => {
    const selection = button.dataset.filter;
    document.querySelectorAll('.filter').forEach(b => b.classList.toggle('active', b === button));
    pins.forEach(pin => pin.hidden = selection !== 'ALL' && pin.dataset.status !== selection);
  }));
  async function refresh() {
    try {
      const resp = await fetch('/api/status/', {credentials:'same-origin', cache:'no-store'});
      if (!resp.ok) return;
      const data = await resp.json();
      for (const k of ['total', 'bodega', 'ruta', 'entregado', 'rechazado', 'alertas']) {
        const element = document.getElementById('kpi-' + k);
        if (element) element.textContent = data.summary[k];
      }
      const lookup = new Map(data.trucks.map(t => [t.code, t]));
      pins.forEach(pin => {
        const t = lookup.get(pin.dataset.code); if (!t) return;
        pin.dataset.temp = t.temp === null ? '—' : String(t.temp);
        pin.classList.toggle('pin-red', t.severity === 'critica');
      });
    } catch (e) { /* Se mantiene último estado visible cuando no hay red */ }
  }
  setInterval(refresh, 20000);
})();
