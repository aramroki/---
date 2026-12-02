// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Поиск мест и геометрия для D1-версии.

import type { Env, Place } from './types';

const EARTH_RADIUS_KM = 6371.0088;

export function haversineKm(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number,
): number {
  const phi1 = (lat1 * Math.PI) / 180;
  const phi2 = (lat2 * Math.PI) / 180;
  const dPhi = ((lat2 - lat1) * Math.PI) / 180;
  const dLambda = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dPhi / 2) ** 2 +
    Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(Math.min(1, a)));
}

export function parseCoordinates(text: string): { lat: number; lon: number } | null {
  const parts = text.trim().split(/[\s,;]+/).filter(Boolean);
  if (parts.length !== 2) return null;
  const lat = Number(parts[0]);
  const lon = Number(parts[1]);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) return null;
  return { lat, lon };
}

export function parseRadius(text: string): number | null {
  const value = text.trim();
  if (!/^\d+$/.test(value)) return null;
  const radius = Number(value);
  return radius >= 10 && radius <= 50 ? radius : null;
}

export async function allPlaces(env: Env): Promise<Place[]> {
  const result = await env.DB.prepare(
    `SELECT id, name, name_ru, name_kk, lat, lon, region, district, place
     FROM settlements ORDER BY id`,
  ).all<Place>();
  return result.results;
}

export async function searchPlaces(env: Env, query: string): Promise<Place[]> {
  const needle = query.trim().toLowerCase();
  if (!needle) return [];
  const places = await allPlaces(env);
  const matches = places.filter((place) => {
    const names = [place.name, place.name_ru, place.name_kk]
      .filter((value): value is string => Boolean(value))
      .map((value) => value.toLowerCase());
    return names.some((name) => name.includes(needle));
  });
  matches.sort((left, right) => {
    const leftExact = [left.name, left.name_ru, left.name_kk]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase() === needle);
    const rightExact = [right.name, right.name_ru, right.name_kk]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase() === needle);
    return Number(rightExact) - Number(leftExact) || left.name.localeCompare(right.name);
  });
  return matches.slice(0, 10);
}

export async function nearestPlaces(
  env: Env,
  lat: number,
  lon: number,
  limit = 5,
): Promise<Place[]> {
  const places = await allPlaces(env);
  return places
    .map((place) => ({ place, distance: haversineKm(lat, lon, place.lat, place.lon) }))
    .sort((left, right) => left.distance - right.distance)
    .slice(0, limit)
    .map((item) => item.place);
}
