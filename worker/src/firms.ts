// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// NASA FIRMS Area API: загрузка, разбор CSV и кластеризация.

import { expandBboxKm, formatBbox, KZ_BBOX, splitBbox, type BBox } from './area';
import { haversineKm } from './places';
import type { Env } from './types';

const API_BASE = 'https://firms.modaps.eosdis.nasa.gov/api/area/csv';
const DEFAULT_SOURCES = ['VIIRS_SNPP_NRT', 'VIIRS_NOAA20_NRT', 'VIIRS_NOAA21_NRT'];

export interface FirePoint {
  lat: number;
  lon: number;
  acqDate: string;
  acqTime: string;
  satellite: string;
  confidence: string;
  frp: number | null;
  daynight: string | null;
  source: string;
  hotspotType: number | null;
}

export interface FireCluster {
  id: string;
  lat: number;
  lon: number;
  points: FirePoint[];
  acquiredUtc: Date;
  maxFrp: number | null;
}

export function parseFirmsCsv(text: string, source: string): FirePoint[] {
  const lines = text.trim().split(/\r?\n/);
  if (lines.length < 2) return [];
  const header = lines[0].split(',').map((value) => value.trim().toLowerCase());
  const index = (name: string): number => header.indexOf(name);
  const points: FirePoint[] = [];

  for (const line of lines.slice(1)) {
    const values = line.split(',');
    const lat = Number(values[index('latitude')]);
    const lon = Number(values[index('longitude')]);
    const date = values[index('acq_date')] || '';
    const rawTime = (values[index('acq_time')] || '').trim().padStart(4, '0');
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    if (!/^\d{4}$/.test(rawTime)) continue;
    const hour = Number(rawTime.slice(0, 2));
    const minute = Number(rawTime.slice(2));
    if (hour > 23 || minute > 59) continue;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) continue;
    const frpRaw = Number(values[index('frp')]);
    const typeRaw = Number(values[index('type')]);
    points.push({
      lat,
      lon,
      acqDate: date,
      acqTime: rawTime,
      satellite: values[index('satellite')] || '',
      confidence: values[index('confidence')] || '',
      frp: Number.isFinite(frpRaw) ? frpRaw : null,
      daynight: values[index('daynight')] || null,
      source,
      hotspotType: Number.isFinite(typeRaw) && index('type') >= 0 ? typeRaw : null,
    });
  }
  return points;
}

function acquired(point: FirePoint): Date {
  return new Date(
    `${point.acqDate}T${point.acqTime.slice(0, 2)}:${point.acqTime.slice(2)}:00Z`,
  );
}

export function clusterFires(points: FirePoint[], radiusKm = 5): FireCluster[] {
  if (!points.length) return [];
  const parent = points.map((_, index) => index);
  const find = (index: number): number => {
    while (parent[index] !== index) {
      parent[index] = parent[parent[index]];
      index = parent[index];
    }
    return index;
  };
  const union = (left: number, right: number): void => {
    const a = find(left);
    const b = find(right);
    if (a !== b) parent[b] = a;
  };

  const cellSize = radiusKm / 55;
  const grid = new Map<string, number[]>();
  points.forEach((point, index) => {
    const key = `${Math.floor(point.lat / cellSize)}:${Math.floor(point.lon / cellSize)}`;
    const latCell = Math.floor(point.lat / cellSize);
    const lonCell = Math.floor(point.lon / cellSize);
    for (let dx = -2; dx <= 2; dx += 1) {
      for (let dy = -2; dy <= 2; dy += 1) {
        for (const other of grid.get(`${latCell + dx}:${lonCell + dy}`) ?? []) {
          if (haversineKm(point.lat, point.lon, points[other].lat, points[other].lon) <= radiusKm) {
            union(index, other);
          }
        }
      }
    }
    grid.set(key, [...(grid.get(key) ?? []), index]);
  });

  const groups = new Map<number, FirePoint[]>();
  points.forEach((point, index) => {
    const root = find(index);
    groups.set(root, [...(groups.get(root) ?? []), point]);
  });

  return [...groups.values()].map((members) => {
    const lat = members.reduce((sum, point) => sum + point.lat, 0) / members.length;
    const lon = members.reduce((sum, point) => sum + point.lon, 0) / members.length;
    const first = members.reduce((oldest, point) =>
      acquired(point) < acquired(oldest) ? point : oldest,
    );
    const frp = members.map((point) => point.frp).filter((value): value is number => value !== null);
    const time = acquired(first);
    return {
      id: `${time.toISOString().slice(0, 16).replace(/[-:T]/g, '')}Z-${lat.toFixed(3)}-${lon.toFixed(3)}`,
      lat,
      lon,
      points: members,
      acquiredUtc: time,
      maxFrp: frp.length ? Math.max(...frp) : null,
    };
  });
}

function inBbox(point: FirePoint, bbox: BBox): boolean {
  return (
    point.lat >= bbox.south &&
    point.lat <= bbox.north &&
    point.lon >= bbox.west &&
    point.lon <= bbox.east
  );
}

export async function fetchClusters(env: Env): Promise<FireCluster[]> {
  const key = env.FIRMS_MAP_KEY;
  if (!key || key.includes('PLACEHOLDER')) return [];

  const bbox = expandBboxKm(KZ_BBOX, Number(env.FIRMS_BUFFER_KM ?? '120'));
  const tiles = splitBbox(bbox);
  const sources = (env.FIRMS_SOURCES ?? DEFAULT_SOURCES.join(',')).split(',').filter(Boolean);
  const dayRange = env.FIRMS_DAY_RANGE ?? '1';
  const seen = new Set<string>();
  const points: FirePoint[] = [];

  for (const source of sources) {
    for (const tile of tiles) {
      const url = `${API_BASE}/${key}/${source}/${formatBbox(tile)}/${dayRange}`;
      try {
        const response = await fetch(url);
        if (!response.ok) continue;
        const text = await response.text();
        for (const point of parseFirmsCsv(text, source)) {
          const dedupe = `${point.lat.toFixed(5)}:${point.lon.toFixed(5)}:${point.acqDate}:${point.acqTime}:${point.satellite}`;
          if (seen.has(dedupe) || !inBbox(point, bbox)) continue;
          seen.add(dedupe);
          points.push(point);
        }
      } catch {
        // Один тайл не должен ронять весь опрос.
      }
    }
  }
  return clusterFires(points, Number(env.CLUSTER_RADIUS_KM ?? '5'));
}
