// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { haversineKm, nearestPlaces, parseCoordinates, parseRadius, searchPlaces } from '../src/places';
import type { Env, Place } from '../src/types';

const PLACES: Place[] = [
  { id: 1, name: 'Almaty', name_ru: 'Алматы', name_kk: 'Алматы', lat: 43.24, lon: 76.95, region: 'Almaty', district: null, place: 'city' },
  { id: 2, name: 'Saryan', name_ru: 'Сарыан', name_kk: 'Сарыан', lat: 49.5, lon: 75.0, region: 'Karaganda', district: null, place: 'village' },
];

function fakeEnv(): Env {
  return {
    DB: {
      prepare: () => ({
        all: async () => ({ results: PLACES }),
        bind: () => ({ all: async () => ({ results: PLACES }) }),
      }),
    },
    BOT_TOKEN: 'test',
    WEBHOOK_SECRET: 'test',
  } as unknown as Env;
}

test('гаверсинус: 1 градус широты около 111 км', () => {
  assert.ok(haversineKm(50, 80, 51, 80) > 110);
  assert.ok(haversineKm(50, 80, 51, 80) < 112);
});

test('разбор координат и радиуса', () => {
  assert.deepEqual(parseCoordinates('50.12, 71.43'), { lat: 50.12, lon: 71.43 });
  assert.equal(parseCoordinates('100 200'), null);
  assert.equal(parseRadius('25'), 25);
  assert.equal(parseRadius('51'), null);
});

test('поиск по русскому и казахскому названию', async () => {
  const found = await searchPlaces(fakeEnv(), 'АЛМАТЫ');
  assert.equal(found.length, 1);
  assert.equal(found[0].id, 1);
});

test('ближайшее место по координатам', async () => {
  const found = await nearestPlaces(fakeEnv(), 49.51, 75.01);
  assert.equal(found[0].id, 2);
});
