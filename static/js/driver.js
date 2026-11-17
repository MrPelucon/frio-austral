(() => {
  'use strict';
  const dot = document.getElementById('signal-dot');
  const label = document.getElementById('network-label');
  const panel = document.getElementById('thermal-panel');
  const criticalBanner = document.getElementById('critical-banner');
  const stateLabel = document.getElementById('thermal-state');
  const timestamp = document.getElementById('thermal-timestamp');
  const thermometer = document.getElementById('thermo-value');
  const enableButton = document.getElementById('sound-enable');
  const soundStatus = document.getElementById('sound-status');
  let audioContext = null;
  let lastCritical = panel ? ['ALERTA_CRITICA', 'CADENA_ROTA'].includes(panel.dataset.state) : false;
  let audioEnabled = false;

  function networkStatus(connected) {
    if (!dot || !label) return;
    dot.classList.toggle('offline', !connected);
    label.textContent = connected ? 'SERVIDOR CONECTADO (datos demo)' : 'SIN SERVIDOR · consultar cliente SQLite offline';
  }

  function beep() {
    if (!audioEnabled || !audioContext) return;
    if (audioContext.state === 'suspended') audioContext.resume().catch(() => {});
    for (const delay of [0, 0.32, 0.64]) {
      const oscillator = audioContext.createOscillator();
      const gain = audioContext.createGain();
      oscillator.type = 'square';
      oscillator.frequency.value = 870;
      gain.gain.setValueAtTime(0.05, audioContext.currentTime + delay);
      oscillator.connect(gain);
      gain.connect(audioContext.destination);
      oscillator.start(audioContext.currentTime + delay);
      oscillator.stop(audioContext.currentTime + delay + 0.18);
    }
  }

  if (enableButton) enableButton.addEventListener('click', async () => {
    const AudioContextConstructor = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextConstructor) {
      soundStatus.textContent = 'El navegador no admite sonidos Web Audio; usar alerta visual.';
      return;
    }
    try {
      audioContext = audioContext || new AudioContextConstructor();
      await audioContext.resume();
      audioEnabled = audioContext.state === 'running';
      enableButton.textContent = audioEnabled ? 'Sonido de alarmas habilitado' : 'Habilitar sonido de alarmas';
      enableButton.disabled = audioEnabled;
      soundStatus.textContent = audioEnabled ? 'El sonido se activará automáticamente ante una nueva alerta crítica.' : 'Permiso de audio no disponible.';
      if (lastCritical && audioEnabled) beep();
    } catch (_) {
      soundStatus.textContent = 'El navegador bloqueó el sonido; la alerta visual permanece activa.';
    }
  });

  function setThermalState(info) {
    if (!panel || !info) return;
    const critical = info.critical === true;
    if (criticalBanner) criticalBanner.hidden = !critical;
    if (stateLabel) stateLabel.textContent = info.state;
    if (timestamp) timestamp.textContent = info.recorded_at || 'Sin datos';
    if (thermometer) {
      thermometer.textContent = info.temperature_c === null ? '— °C' : `${Number(info.temperature_c).toFixed(1)} °C`;
      thermometer.classList.toggle('critical-temp', critical);
      thermometer.classList.toggle('warning-temp', !critical && ['PRECAUCION', 'RIESGO_RUPTURA'].includes(info.state));
    }
    if (critical && !lastCritical) beep();
    lastCritical = critical;
  }

  async function refresh() {
    if (!panel) return;
    try {
      const response = await fetch(panel.dataset.statusUrl, { credentials: 'same-origin', cache: 'no-store' });
      if (!response.ok) { networkStatus(false); return; }
      const info = await response.json();
      setThermalState(info);
      networkStatus(true);
    } catch (_) { networkStatus(false); }
  }

  window.addEventListener('offline', () => networkStatus(false));
  window.addEventListener('online', refresh);
  refresh();
  window.setInterval(refresh, 10000);
})();
