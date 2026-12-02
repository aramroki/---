// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Примерные коэффициенты скорости распространения — требуют калибровки.

export interface TimeRange {
  minHours: number;
  maxHours: number;
}

const BASE_KMH: Record<string, number> = {
  steppe: 0.8,
  shrub: 0.5,
  forest: 0.3,
  agriculture: 0.6,
  unknown: 0.5,
};

export function estimateSpeedKmh(
  windKmh: number,
  humidityPct: number,
  fuel: string,
): number {
  const base = BASE_KMH[fuel] ?? BASE_KMH.unknown;
  const windFactor = 1 + 0.15 * Math.max(windKmh, 0);
  const humidityFactor = Math.min(1.5, Math.max(0.3, 1 - 0.5 * (humidityPct - 30) / 100));
  return Math.min(30, Math.max(0.05, base * windFactor * humidityFactor));
}

export function estimateTimeRange(
  distanceKm: number,
  windKmh: number,
  humidityPct: number,
  fuel: string,
): TimeRange {
  if (distanceKm <= 0) return { minHours: 0, maxHours: 0 };
  const speed = estimateSpeedKmh(windKmh, humidityPct, fuel);
  return {
    minHours: distanceKm / (speed * 1.5),
    maxHours: distanceKm / Math.max(speed * 0.5, 0.05),
  };
}
