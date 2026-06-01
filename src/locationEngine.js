export const EARTH_RADIUS_METERS = 6371008.8;

export const PRESETS = [
  { id: 'tiananmen', name: '北京 · 天安门', lat: 39.908722, lng: 116.397499 },
  { id: 'lujiazui', name: '上海 · 陆家嘴', lat: 31.239666, lng: 121.499809 },
  { id: 'shenzhen-bay', name: '深圳 · 深圳湾', lat: 22.52153, lng: 113.94436 },
  { id: 'west-lake', name: '杭州 · 西湖', lat: 30.246026, lng: 120.15044 },
  { id: 'canton-tower', name: '广州 · 广州塔', lat: 23.10647, lng: 113.32446 },
  { id: 'custom', name: '自定义坐标', lat: 31.230416, lng: 121.473701 }
];

export function clampCoordinate(value, min, max) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    throw new TypeError('坐标必须是有效数字');
  }
  return Math.min(Math.max(parsed, min), max);
}

export function normalizeLocation({ lat, lng, accuracy = 25, speed = 0, heading = 0 }) {
  return {
    lat: clampCoordinate(lat, -90, 90),
    lng: clampCoordinate(lng, -180, 180),
    accuracy: Math.max(1, Math.min(Number(accuracy) || 25, 5000)),
    speed: Math.max(0, Math.min(Number(speed) || 0, 90)),
    heading: ((Number(heading) || 0) % 360 + 360) % 360,
    timestamp: new Date().toISOString()
  };
}

export function metersToLatitudeDegrees(meters) {
  return (meters / EARTH_RADIUS_METERS) * (180 / Math.PI);
}

export function metersToLongitudeDegrees(meters, latitude) {
  const latitudeRadians = latitude * Math.PI / 180;
  const divisor = EARTH_RADIUS_METERS * Math.cos(latitudeRadians);
  if (Math.abs(divisor) < 1e-9) return 0;
  return (meters / divisor) * (180 / Math.PI);
}

export function projectMovement(location, elapsedSeconds) {
  const normalized = normalizeLocation(location);
  const distanceMeters = normalized.speed * Math.max(0, Number(elapsedSeconds) || 0);
  const headingRadians = normalized.heading * Math.PI / 180;
  const northMeters = Math.cos(headingRadians) * distanceMeters;
  const eastMeters = Math.sin(headingRadians) * distanceMeters;

  return normalizeLocation({
    ...normalized,
    lat: normalized.lat + metersToLatitudeDegrees(northMeters),
    lng: normalized.lng + metersToLongitudeDegrees(eastMeters, normalized.lat)
  });
}

export function buildSharePayload(location, label = '虚拟定位') {
  const normalized = normalizeLocation(location);
  const lat = normalized.lat.toFixed(6);
  const lng = normalized.lng.toFixed(6);
  return {
    label,
    geoUri: `geo:${lat},${lng};u=${Math.round(normalized.accuracy)}`,
    mapUrl: `https://maps.google.com/?q=${lat},${lng}`,
    json: JSON.stringify({ label, ...normalized }, null, 2)
  };
}

export function formatCoordinate(value, positiveSuffix, negativeSuffix) {
  const numeric = Number(value);
  const suffix = numeric >= 0 ? positiveSuffix : negativeSuffix;
  return `${Math.abs(numeric).toFixed(6)}° ${suffix}`;
}
