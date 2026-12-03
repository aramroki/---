// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Backtest архива FIRMS в Worker: пилоты и вся страна, табель точности.

import { clusterFires, type FireCluster, type FirePoint } from './firms';
import { haversineKm } from './places';
import { evaluate } from './risk';
import { estimateTimeRange } from './spread';
import type { Env } from './types';
import { getWeather, type WeatherSnapshot } from './weather';

interface Place {
  name: string;
  lat: number;
  lon: number;
  radius_km: number;
}

interface ArchiveRow {
  lat: number;
  lon: number;
  acq_date: string;
  acq_time: string;
  satellite: string | null;
  frp: number | null;
  hotspot_type: number | null;
}

interface TruthRow {
  cluster_id: string;
  place: string;
  actual_threat: number;
  observed_hours: number | null;
}

function median(values: number[]): number | null {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

function pollDelay(acquired: Date, minutes: number): number {
  const minuteOfDay = acquired.getUTCHours() * 60 + acquired.getUTCMinutes();
  const next = (Math.floor(minuteOfDay / minutes) + 1) * minutes;
  return (next - minuteOfDay) / 60;
}

async function evaluatePlace(
  env: Env,
  scope: string,
  place: Place,
  clusters: FireCluster[],
  weatherByCluster: Map<string, WeatherSnapshot | null>,
  truthMap: Map<string, TruthRow>,
): Promise<number> {
  const stats = {
    candidates: 0,
    alerts: 0,
    night: 0,
    wind: 0,
    industrial: 0,
    noWeather: 0,
    delays: [] as number[],
    errors: [] as number[],
    falseAlarms: 0,
    misses: 0,
    hasTruth: false,
  };

  for (const cluster of clusters) {
    const distance = haversineKm(cluster.lat, cluster.lon, place.lat, place.lon);
    if (distance > place.radius_km) continue;
    stats.candidates += 1;
    const weather = weatherByCluster.get(cluster.id) ?? null;
    const decision = await evaluate(env, cluster, weather, {
      id: 0,
      name: place.name,
      lat: place.lat,
      lon: place.lon,
      radius_km: place.radius_km,
    });

    if (decision.shouldAlert) {
      stats.alerts += 1;
      stats.delays.push(pollDelay(cluster.acquiredUtc, Number(env.POLL_MINUTES ?? '20')));
      if (weather) {
        const eta = estimateTimeRange(
          distance,
          weather.windSpeedKmh,
          weather.humidityPct,
          'steppe',
        );
        const observed = truthMap.get(`${cluster.id}|${place.name}`)?.observed_hours;
        if (observed !== null && observed !== undefined) {
          stats.errors.push(Math.abs((eta.minHours + eta.maxHours) / 2 - observed));
        }
      }
    } else if (decision.reason === 'night_too_weak') {
      stats.night += 1;
    } else if (decision.reason === 'wrong_wind') {
      stats.wind += 1;
    } else if (decision.reason === 'industrial') {
      stats.industrial += 1;
    } else if (decision.reason === 'no_weather') {
      stats.noWeather += 1;
    }

    const truth = truthMap.get(`${cluster.id}|${place.name}`);
    if (truth) {
      stats.hasTruth = true;
      const actual = truth.actual_threat === 1;
      if (decision.shouldAlert && !actual) stats.falseAlarms += 1;
      if (!decision.shouldAlert && actual) stats.misses += 1;
    }
  }

  await env.DB.prepare(
    `INSERT OR REPLACE INTO backtest_summary
     (scope, place, candidates, alerts, suppressed_night, suppressed_wind,
      suppressed_industrial, suppressed_no_weather, false_alarms, misses,
      median_delay_h, time_error_h, note)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  )
    .bind(
      scope,
      place.name,
      stats.candidates,
      stats.alerts,
      stats.night,
      stats.wind,
      stats.industrial,
      stats.noWeather,
      stats.hasTruth ? stats.falseAlarms : null,
      stats.hasTruth ? stats.misses : null,
      median(stats.delays),
      median(stats.errors),
      stats.hasTruth
        ? 'по размеченной истине'
        : 'прокси-оценка; проверенная точность не заявлена',
    )
    .run();
  return 1;
}

export async function runBacktest(env: Env): Promise<number> {
  const pilots = (await env.DB.prepare(
    'SELECT name, lat, lon, radius_km FROM pilot_places ORDER BY id',
  ).all<Place>()).results;
  const archive = (await env.DB.prepare(
    'SELECT lat, lon, acq_date, acq_time, satellite, frp, hotspot_type FROM archive_fires',
  ).all<ArchiveRow>()).results;
  if (!archive.length) return 0;

  const truth = (await env.DB.prepare(
    'SELECT cluster_id, place, actual_threat, observed_hours FROM ground_truth',
  ).all<TruthRow>()).results;
  const truthMap = new Map(truth.map((row) => [`${row.cluster_id}|${row.place}`, row]));

  const points: FirePoint[] = archive.map((row) => ({
    lat: row.lat,
    lon: row.lon,
    acqDate: row.acq_date,
    acqTime: row.acq_time,
    satellite: row.satellite ?? '',
    confidence: '',
    frp: row.frp,
    daynight: null,
    source: 'archive',
    hotspotType: row.hotspot_type,
  }));
  const clusters = clusterFires(points, Number(env.CLUSTER_RADIUS_KM ?? '5'));

  const weatherByCluster = new Map<string, WeatherSnapshot | null>();
  for (const cluster of clusters.slice(0, 30)) {
    weatherByCluster.set(
      cluster.id,
      await getWeather(env, cluster.lat, cluster.lon, cluster.acquiredUtc),
    );
  }

  let written = 0;
  for (const pilot of pilots) {
    written += await evaluatePlace(env, 'pilot', pilot, clusters, weatherByCluster, truthMap);
  }

  // Вся страна: только пункты, попавшие в радиус пожаров, а не все 16 764 сразу.
  for (const cluster of clusters) {
    const delta = 0.6; // ~60 км по широте, запас на радиус 50 км
    const nearby = (await env.DB.prepare(
      `SELECT name, lat, lon, 25 AS radius_km FROM settlements
       WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ? LIMIT 100`,
    )
      .bind(cluster.lat - delta, cluster.lat + delta, cluster.lon - delta, cluster.lon + delta)
      .all<Place>()).results;
    for (const place of nearby) {
      if (haversineKm(cluster.lat, cluster.lon, place.lat, place.lon) > 25) continue;
      written += await evaluatePlace(
        env,
        'country',
        { ...place, name: `${place.name} #${place.lat.toFixed(2)},${place.lon.toFixed(2)}` },
        [cluster],
        weatherByCluster,
        truthMap,
      );
    }
  }
  return written;
}
