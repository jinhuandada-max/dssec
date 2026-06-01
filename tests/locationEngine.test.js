import assert from 'node:assert/strict';
import {
  buildSharePayload,
  formatCoordinate,
  normalizeLocation,
  projectMovement
} from '../src/locationEngine.js';

const normalized = normalizeLocation({ lat: '39.9', lng: '116.3', accuracy: 12, speed: 1.5, heading: 450 });
assert.equal(normalized.lat, 39.9);
assert.equal(normalized.lng, 116.3);
assert.equal(normalized.accuracy, 12);
assert.equal(normalized.heading, 90);

assert.throws(() => normalizeLocation({ lat: 'abc', lng: 0 }), /有效数字/);
assert.equal(normalizeLocation({ lat: 120, lng: -220 }).lat, 90);
assert.equal(normalizeLocation({ lat: 120, lng: -220 }).lng, -180);

const movedEast = projectMovement({ lat: 0, lng: 0, speed: 10, heading: 90 }, 10);
assert.ok(movedEast.lng > 0.0008 && movedEast.lng < 0.001);
assert.ok(Math.abs(movedEast.lat) < 0.000001);

const payload = buildSharePayload({ lat: 31.23, lng: 121.47, accuracy: 30 }, '上海测试点');
assert.equal(payload.geoUri, 'geo:31.230000,121.470000;u=30');
assert.ok(payload.mapUrl.includes('31.230000,121.470000'));
assert.ok(JSON.parse(payload.json).label === '上海测试点');

assert.equal(formatCoordinate(-12.5, 'N', 'S'), '12.500000° S');
console.log('locationEngine tests passed');
