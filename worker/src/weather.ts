// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Open-Meteo Archive: ветер и влажность на час засечки, кэш в D1.

import type { Env } from './types';

export interface WeatherSnapshot {
  lat: number;
  lon: number;
  windSpeedKmh: number;
  windDirectionFromDeg: number;
  humidityPct: number;
  observedAt: string;
  fetchedAt: string;
}

interface OpenMeteoResponse {
  hourly?: {
    time?: string[];
    wind_speed_10m?: number[];
    wind_direction_10m?: number[];
    relative_humidity_2m?: number[];
  };
}

function cacheKey(lat: number, lon: number, date: string): string {
  return `${(Math.round(lat / 0.2) * 0.2).toFixed(2)}:${(Math.round(lon / 0.2) * 0.2).toFixed(2)}|${date}`;
}

function d1Time(value: string): number {
  return Date.parse(`${value.replace(' ', 'T')}Z`);
}

async function cached(env: Env, key: string): Promise<WeatherSnapshot | null> {
  const row = (await env.DB.prepare('SELECT payload, fetched_at FROM weather_cache WHERE cache_key = ?')
    .bind(key)
    .first()) as { payload: string; fetched_at: string } | null;
  if (!row) return null;
  const ttlMinutes = Number(env.WEATHER_CACHE_MINUTES ?? '45');
  if (Date.now() - d1Time(row.fetched_at) > ttlMinutes * 60_000) return null;
  try {
    return JSON.parse(row.payload) as WeatherSnapshot;
  } catch {
    return null;
  }
}

export async function getWeather(
  env: Env,
  lat: number,
  lon: number,
  acquiredUtc: Date,
): Promise<WeatherSnapshot | null> {
  const date = acquiredUtc.toISOString().slice(0, 10);
  const key = cacheKey(lat, lon, date);
  const existing = await cached(env, key);
  if (existing) return existing;

  const url = new URL('https://archive-api.open-meteo.com/v1/archive');
  url.searchParams.set('latitude', key.split(':')[0]);
  url.searchParams.set('longitude', key.split(':')[1].split('|')[0]);
  url.searchParams.set('start_date', date);
  url.searchParams.set('end_date', date);
  url.searchParams.set(
    'hourly',
    'wind_speed_10m,wind_direction_10m,relative_humidity_2m',
  );
  url.searchParams.set('wind_speed_unit', 'kmh');
  url.searchParams.set('timezone', 'UTC');

  let payload: OpenMeteoResponse | null = null;
  try {
    const response = await fetch(url.toString());
    if (response.ok) payload = (await response.json()) as OpenMeteoResponse;
  } catch {
    return null;
  }
  const hourly = payload?.hourly;
  const times = hourly?.time ?? [];
  if (!times.length) return null;

  const target = Date.parse(`${date}T${String(acquiredUtc.getUTCHours()).padStart(2, '0')}:00:00Z`);
  let best = 0;
  let bestDiff = Infinity;
  times.forEach((time: string, index: number) => {
    const diff = Math.abs(Date.parse(`${time}Z`) - target);
    if (diff < bestDiff) {
      bestDiff = diff;
      best = index;
    }
  });
  const speed = hourly?.wind_speed_10m?.[best];
  const direction = hourly?.wind_direction_10m?.[best];
  const humidity = hourly?.relative_humidity_2m?.[best];
  if (speed === undefined || direction === undefined || humidity === undefined) return null;

  const snapshot: WeatherSnapshot = {
    lat,
    lon,
    windSpeedKmh: Number(speed),
    windDirectionFromDeg: Number(direction),
    humidityPct: Number(humidity),
    observedAt: times[best],
    fetchedAt: new Date().toISOString(),
  };
  await env.DB.prepare(
    `INSERT INTO weather_cache (cache_key, payload, fetched_at)
     VALUES (?, ?, datetime('now'))
     ON CONFLICT(cache_key) DO UPDATE SET
       payload = excluded.payload, fetched_at = datetime('now')`,
  )
    .bind(key, JSON.stringify(snapshot))
    .run();
  return snapshot;
}
