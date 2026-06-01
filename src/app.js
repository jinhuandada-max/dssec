import {
  PRESETS,
  buildSharePayload,
  formatCoordinate,
  normalizeLocation,
  projectMovement
} from './locationEngine.js';

const state = {
  active: false,
  timer: null,
  location: normalizeLocation(PRESETS[0]),
  trail: []
};

const elements = {
  preset: document.querySelector('#preset'),
  latitude: document.querySelector('#latitude'),
  longitude: document.querySelector('#longitude'),
  accuracy: document.querySelector('#accuracy'),
  speed: document.querySelector('#speed'),
  heading: document.querySelector('#heading'),
  status: document.querySelector('#status'),
  activate: document.querySelector('#activate'),
  pause: document.querySelector('#pause'),
  copy: document.querySelector('#copy'),
  export: document.querySelector('#export'),
  currentLat: document.querySelector('#currentLat'),
  currentLng: document.querySelector('#currentLng'),
  currentAccuracy: document.querySelector('#currentAccuracy'),
  currentSpeed: document.querySelector('#currentSpeed'),
  currentTime: document.querySelector('#currentTime'),
  mapMarker: document.querySelector('#mapMarker'),
  accuracyRing: document.querySelector('#accuracyRing'),
  trailPath: document.querySelector('#trailPath'),
  log: document.querySelector('#log'),
  shareOutput: document.querySelector('#shareOutput')
};

function initPresets() {
  PRESETS.forEach((preset) => {
    const option = document.createElement('option');
    option.value = preset.id;
    option.textContent = preset.name;
    elements.preset.append(option);
  });
  applyPreset(PRESETS[0].id);
}

function applyPreset(id) {
  const preset = PRESETS.find((item) => item.id === id) ?? PRESETS[0];
  elements.latitude.value = preset.lat;
  elements.longitude.value = preset.lng;
}

function readFormLocation() {
  return normalizeLocation({
    lat: elements.latitude.value,
    lng: elements.longitude.value,
    accuracy: elements.accuracy.value,
    speed: elements.speed.value,
    heading: elements.heading.value
  });
}

function projectToCanvas(location) {
  const x = ((location.lng + 180) / 360) * 100;
  const y = ((90 - location.lat) / 180) * 100;
  return {
    x: Math.max(4, Math.min(96, x)),
    y: Math.max(4, Math.min(96, y))
  };
}

function renderMap() {
  const point = projectToCanvas(state.location);
  elements.mapMarker.setAttribute('cx', point.x);
  elements.mapMarker.setAttribute('cy', point.y);
  elements.accuracyRing.setAttribute('cx', point.x);
  elements.accuracyRing.setAttribute('cy', point.y);
  elements.accuracyRing.setAttribute('r', Math.max(4, Math.min(18, state.location.accuracy / 15)));

  const path = state.trail.map((trailPoint, index) => {
    const projected = projectToCanvas(trailPoint);
    return `${index === 0 ? 'M' : 'L'} ${projected.x.toFixed(2)} ${projected.y.toFixed(2)}`;
  }).join(' ');
  elements.trailPath.setAttribute('d', path);
}

function renderLocation() {
  elements.currentLat.textContent = formatCoordinate(state.location.lat, 'N', 'S');
  elements.currentLng.textContent = formatCoordinate(state.location.lng, 'E', 'W');
  elements.currentAccuracy.textContent = `± ${Math.round(state.location.accuracy)} 米`;
  elements.currentSpeed.textContent = `${state.location.speed.toFixed(1)} m/s`;
  elements.currentTime.textContent = new Intl.DateTimeFormat('zh-CN', {
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  }).format(new Date(state.location.timestamp));
  elements.status.textContent = state.active ? '虚拟定位运行中' : '定位已暂停';
  elements.status.dataset.active = String(state.active);
  renderMap();
}

function appendLog(message) {
  const item = document.createElement('li');
  item.textContent = `${new Date().toLocaleTimeString('zh-CN')} · ${message}`;
  elements.log.prepend(item);
  [...elements.log.children].slice(6).forEach((node) => node.remove());
}

function tick() {
  state.location = projectMovement(state.location, 1);
  state.trail.push(state.location);
  state.trail = state.trail.slice(-16);
  renderLocation();
}

function activate() {
  try {
    state.location = readFormLocation();
    state.trail = [state.location];
    state.active = true;
    clearInterval(state.timer);
    state.timer = setInterval(tick, 1000);
    appendLog('已启用应用内虚拟坐标');
    renderLocation();
  } catch (error) {
    appendLog(error.message);
  }
}

function pause() {
  state.active = false;
  clearInterval(state.timer);
  state.timer = null;
  appendLog('已暂停位置推演');
  renderLocation();
}

async function copyGeoUri() {
  const payload = buildSharePayload(state.location, elements.preset.selectedOptions[0]?.textContent);
  elements.shareOutput.value = payload.geoUri;
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(payload.geoUri);
    appendLog('Geo URI 已复制到剪贴板');
  } else {
    elements.shareOutput.select();
    document.execCommand('copy');
    appendLog('Geo URI 已选中，可手动复制');
  }
}

function exportJson() {
  const payload = buildSharePayload(state.location, elements.preset.selectedOptions[0]?.textContent);
  elements.shareOutput.value = payload.json;
  const blob = new Blob([payload.json], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'virtual-location.json';
  link.click();
  URL.revokeObjectURL(url);
  appendLog('已导出虚拟定位 JSON');
}

elements.preset.addEventListener('change', (event) => applyPreset(event.target.value));
elements.activate.addEventListener('click', activate);
elements.pause.addEventListener('click', pause);
elements.copy.addEventListener('click', copyGeoUri);
elements.export.addEventListener('click', exportJson);

initPresets();
renderLocation();
appendLog('准备就绪：本 App 仅模拟应用内坐标，不修改系统 GPS');
