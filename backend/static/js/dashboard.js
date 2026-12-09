(() => {
  const info = document.getElementById('map-info');
  const dataNode = document.getElementById('fleet-data');
  let trucks = dataNode ? JSON.parse(dataNode.textContent) : [];
  let map = null;
  const markers = new Map();

  function showTruck(truck) {
    if (!info) return;
    info.replaceChildren();
    const title = document.createElement('strong');
    title.textContent = `${truck.code} · ${truck.plate}`;
    const city = document.createElement('span');
    city.textContent = truck.city;
    const temp = document.createElement('small');
    temp.textContent = `Última lectura: ${truck.temp === null ? '—' : truck.temp} °C (datos demo)`;
    info.append(title, city, temp);
  }

  function markerColor(truck) {
    if (truck.severity === 'critica' || truck.state === 'RECHAZADO') return '#ef4444';
    if (truck.state === 'ENTREGADO') return '#22c55e';
    if (truck.state === 'RUTA') return '#38bdf8';
    return '#94a3b8';
  }

  function renderMap() {
    const container = document.getElementById('fleet-map');
    if (!container || typeof L === 'undefined') {
      if (container) {
        container.textContent = 'No fue posible cargar el componente de mapa.';
        container.classList.add('map-load-error');
      }
      return;
    }
    if (!map) {
      map = L.map(container).setView([-45.8, -72.2], 5);
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 18,
        attribution: 'Tiles &copy; Esri'
      }).addTo(map);
    }
    markers.forEach(marker => marker.remove());
    markers.clear();
    trucks.forEach(truck => {
      if (!Number.isFinite(truck.latitude) || !Number.isFinite(truck.longitude)) return;
      const icon = L.divIcon({
        className: 'real-fleet-marker',
        html: `<span style="background:${markerColor(truck)}"></span>`,
        iconSize: [16, 16],
        iconAnchor: [8, 8]
      });
      const marker = L.marker([truck.latitude, truck.longitude], {icon})
        .addTo(map)
        .bindPopup(`<strong>${truck.code} · ${truck.plate}</strong><br>${truck.city}<br>${truck.state_label}`);
      marker.on('click', () => showTruck(truck));
      markers.set(truck.code, marker);
    });
  }

  renderMap();
  document.querySelectorAll('.filter').forEach(button => button.addEventListener('click', () => {
    const selection = button.dataset.filter;
    document.querySelectorAll('.filter').forEach(b => b.classList.toggle('active', b === button));
    markers.forEach((marker, code) => {
      const truck = trucks.find(item => item.code === code);
      if (truck) marker.setOpacity(selection === 'ALL' || truck.state === selection ? 1 : 0);
    });
  }));
  async function refresh() {
    try {
      const resp = await fetch('/api/status/', {credentials:'same-origin', cache:'no-store'});
      if (!resp.ok) return;
      const data = await resp.json();
      trucks = data.trucks;
      for (const k of ['total', 'bodega', 'ruta', 'entregado', 'rechazado', 'alertas']) {
        const element = document.getElementById('kpi-' + k);
        if (element) element.textContent = data.summary[k];
      }
      renderMap();
    } catch (e) { /* Se mantiene último estado visible cuando no hay red */ }
  }
  setInterval(refresh, 20000);
})();
