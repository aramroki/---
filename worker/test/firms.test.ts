// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { expandBboxKm, formatBbox, KZ_BBOX, splitBbox } from '../src/area';
import { clusterFires, parseFirmsCsv } from '../src/firms';
import { haversineKm } from '../src/places';
import { angularDifference, bearingDeg, isNight, windCarriesTo } from '../src/risk';
import type { Env } from '../src/types';

const CSV = `latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight
50.0,80.0,340,0.5,0.5,2026-06-15,945,N20,VIIRS,n,2.0NRT,300,25,D
50.001,80.001,340,0.5,0.5,2026-06-15,948,N20,VIIRS,h,2.0NRT,300,20,D
55.0,85.0,330,0.5,0.5,2026-06-15,1003,N21,VIIRS,n,2.0NRT,290,15,D`;

test('разбор NRT CSV и непаддированный acq_time', () => {
  const points = parseFirmsCsv(CSV, 'VIIRS_NOAA20_NRT');
  assert.equal(points.length, 3);
  assert.equal(points[0].acqTime, '0945');
  assert.equal(points[0].source, 'VIIRS_NOAA20_NRT');
});

test('кластеризация соседних точек', () => {
  const clusters = clusterFires(parseFirmsCsv(CSV, 'test'));
  assert.equal(clusters.length, 2);
  assert.equal(clusters[0].points.length, 2);
  assert.ok(clusters[0].maxFrp && clusters[0].maxFrp >= 25);
});

test('буфер и тайлы', () => {
  const expanded = expandBboxKm(KZ_BBOX, 120);
  assert.ok(expanded.west < KZ_BBOX.west);
  assert.ok(expanded.north > KZ_BBOX.north);
  assert.equal(splitBbox(expanded).length, 10);
  assert.equal(formatBbox(KZ_BBOX), '46.0000,40.0000,88.0000,56.0000');
});

test('азимут и условие ветра', () => {
  assert.equal(Math.round(bearingDeg(50, 80, 49.5, 80)), 180);
  assert.equal(angularDifference(350, 10), 20);
  assert.equal(windCarriesTo(50, 80, 49.5, 80, 0, 20, 45), true);
  assert.equal(windCarriesTo(50, 80, 49.5, 80, 180, 20, 45), false);
  assert.ok(haversineKm(50, 80, 51, 80) > 110);
});

test('ночной режим по UTC+5', () => {
  const env = { NIGHT_START_HOUR: '22', NIGHT_END_HOUR: '7' } as unknown as Env;
  assert.equal(isNight(env, new Date('2026-06-15T23:00:00Z')), true);
  assert.equal(isNight(env, new Date('2026-06-15T12:00:00Z')), false);
});
