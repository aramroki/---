// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Прямоугольник Казахстана с буфером и разбиение на тайлы FIRMS.

export interface BBox {
  west: number;
  south: number;
  east: number;
  north: number;
}

export const KZ_BBOX: BBox = { west: 46, south: 40, east: 88, north: 56 };

export function expandBboxKm(bbox: BBox, bufferKm: number): BBox {
  const meanLat = (bbox.south + bbox.north) / 2;
  const latDelta = bufferKm / 111.32;
  const lonDelta = bufferKm / (111.32 * Math.max(Math.cos((meanLat * Math.PI) / 180), 0.2));
  return {
    west: Math.max(-180, bbox.west - lonDelta),
    south: Math.max(-90, bbox.south - latDelta),
    east: Math.min(180, bbox.east + lonDelta),
    north: Math.min(90, bbox.north + latDelta),
  };
}

export function splitBbox(bbox: BBox, maxLat = 10, maxLon = 10): BBox[] {
  const tiles: BBox[] = [];
  let south = bbox.south;
  while (south < bbox.north) {
    const north = Math.min(south + maxLat, bbox.north);
    let west = bbox.west;
    while (west < bbox.east) {
      const east = Math.min(west + maxLon, bbox.east);
      tiles.push({ west, south, east, north });
      west = east;
    }
    south = north;
  }
  return tiles;
}

export function formatBbox(bbox: BBox): string {
  return [bbox.west, bbox.south, bbox.east, bbox.north]
    .map((value) => value.toFixed(4))
    .join(',');
}
