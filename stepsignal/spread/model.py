# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Оценка времени подхода огня диапазоном, а не одним числом."""

from __future__ import annotations

from dataclasses import dataclass

from stepsignal.spread.params import SpreadParams, _clamp


@dataclass(frozen=True)
class TimeRange:
    """Нижняя и верхняя оценка времени до места, часы."""

    min_hours: float
    max_hours: float


def estimate_speed_kmh(
    wind_kmh: float,
    humidity_pct: float,
    fuel_type: str,
    params: SpreadParams,
) -> float:
    """Примерная скорость распространения, км/ч (требует калибровки)."""
    base = params.base_speed_kmh.get(fuel_type, params.base_speed_kmh["unknown"])
    wind_factor = 1.0 + params.wind_coeff * max(wind_kmh, 0.0)
    humidity_factor = _clamp(
        1.0
        - params.humidity_coeff
        * (humidity_pct - params.humidity_reference_pct)
        / 100.0,
        0.3,
        1.5,
    )
    return _clamp(
        base * wind_factor * humidity_factor,
        params.min_speed_kmh,
        params.max_speed_kmh,
    )


def estimate_time_range(
    distance_km: float,
    wind_kmh: float,
    humidity_pct: float,
    fuel_type: str,
    params: SpreadParams,
) -> TimeRange:
    """Диапазон времени, за которое огонь может дойти до места."""
    if distance_km <= 0:
        return TimeRange(0.0, 0.0)
    speed = estimate_speed_kmh(wind_kmh, humidity_pct, fuel_type, params)
    low_speed = max(speed * (1.0 - params.uncertainty), params.min_speed_kmh)
    high_speed = max(speed * (1.0 + params.uncertainty), params.min_speed_kmh)
    return TimeRange(
        min_hours=distance_km / high_speed,
        max_hours=distance_km / low_speed,
    )
