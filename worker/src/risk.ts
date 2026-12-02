// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Правила релевантности: радиус, ветер, ночь, промфильтр.

import type { FireCluster } from './firms';
import { haversineKm } from './places';
import type { Env, Subscription } from './types';
import type { WeatherSnapshot } from './weather';

export interface RiskDecision {
  shouldAlert: boolean;
  reason: string;
  distanceKm: number;
  bearing: number;
  night: boolean;
  serious: boolean;
}

export function bearingDeg(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number,
): number {
  const phi1 = (lat1 * Math.PI) / 180;
  const phi2 = (lat2 * Math.PI) / 180;
  const dLambda = ((lon2 - lon1) * Math.PI) / 180;
  const x = Math.sin(dLambda) * Math.cos(phi2);
  const y =
    Math.cos(phi1) * Math.sin(phi2) -
    Math.sin(phi1) * Math.cos(phi2) * Math.cos(dLambda);
  return ((Math.atan2(x, y) * 180) / Math.PI + 360) % 360;
}

export function angularDifference(first: number, second: number): number {
  return Math.abs(((first - second + 180) % 360) - 180);
}

export function windCarriesTo(
  fireLat: number,
  fireLon: number,
  placeLat: number,
  placeLon: number,
  windFromDeg: number,
  windSpeedKmh: number,
  toleranceDeg: number,
): boolean {
  if (windSpeedKmh < 1) return false;
  const downwind = (windFromDeg + 180) % 360;
  const target = bearingDeg(fireLat, fireLon, placeLat, placeLon);
  return angularDifference(downwind, target) <= toleranceDeg;
}

export function isNight(env: Env, date: Date): boolean {
  const hour = (date.getUTCHours() + 5) % 24; // Казахстан, UTC+5
  const start = Number(env.NIGHT_START_HOUR ?? '22');
  const end = Number(env.NIGHT_END_HOUR ?? '7');
  return start > end ? hour >= start || hour < end : hour >= start && hour < end;
}

function isSerious(env: Env, cluster: FireCluster, weather: WeatherSnapshot, distanceKm: number): boolean {
  return (
    (cluster.maxFrp ?? 0) >= Number(env.SERIOUS_FRP_MW ?? '20') &&
    weather.windSpeedKmh >= Number(env.SERIOUS_WIND_KMH ?? '15') &&
    distanceKm <= Number(env.SERIOUS_DISTANCE_KM ?? '10')
  );
}

export async function isIndustrial(
  env: Env,
  lat: number,
  lon: number,
  hotspotType: number | null,
): Promise<boolean> {
  const rows = (await env.DB.prepare('SELECT lat, lon, radius_km FROM industrial_sources').all<{
    lat: number;
    lon: number;
    radius_km: number;
  }>()).results;
  if (rows.some((row) => haversineKm(lat, lon, row.lat, row.lon) <= row.radius_km)) return true;
  return hotspotType === 2;
}

export async function evaluate(
  env: Env,
  cluster: FireCluster,
  weather: WeatherSnapshot | null,
  subscription: Subscription,
): Promise<RiskDecision> {
  const distanceKm = haversineKm(cluster.lat, cluster.lon, subscription.lat, subscription.lon);
  const bearing = bearingDeg(cluster.lat, cluster.lon, subscription.lat, subscription.lon);
  const night = isNight(env, cluster.acquiredUtc);
  const serious = weather ? isSerious(env, cluster, weather, distanceKm) : false;

  const decision = (
    shouldAlert: boolean,
    reason: string,
  ): RiskDecision => ({ shouldAlert, reason, distanceKm, bearing, night, serious });

  if (distanceKm > subscription.radius_km) return decision(false, 'outside_radius');
  const hotspotType = cluster.points[0]?.hotspotType ?? null;
  if (await isIndustrial(env, cluster.lat, cluster.lon, hotspotType)) {
    return decision(false, 'industrial');
  }
  if (!weather) return decision(false, 'no_weather');
  if (
    !windCarriesTo(
      cluster.lat,
      cluster.lon,
      subscription.lat,
      subscription.lon,
      weather.windDirectionFromDeg,
      weather.windSpeedKmh,
      Number(env.WIND_TOLERANCE_DEG ?? '45'),
    )
  ) {
    return decision(false, 'wrong_wind');
  }
  if (night && !serious) return decision(false, 'night_too_weak');
  return decision(true, 'ok');
}
