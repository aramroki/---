# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Азимут и условие «ветер несёт огонь к месту»."""

from __future__ import annotations

import math

DEFAULT_TOLERANCE_DEG = 45.0


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Азимут от точки 1 к точке 2 в градусах (0 — север, 90 — восток)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_lambda = math.radians(lon2 - lon1)
    x = math.sin(d_lambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(d_lambda)
    return math.degrees(math.atan2(x, y)) % 360.0


def angular_difference(first: float, second: float) -> float:
    """Меньшее угловое расстояние между двумя азимутами, 0..180°."""
    return abs((first - second + 180.0) % 360.0 - 180.0)


def wind_carries_to(
    fire_lat: float,
    fire_lon: float,
    place_lat: float,
    place_lon: float,
    wind_from_deg: float,
    *,
    tolerance_deg: float = DEFAULT_TOLERANCE_DEG,
    wind_speed_kmh: float | None = None,
) -> bool:
    """True, если ветер несёт огонь от пожара в сторону места.

    Open-Meteo отдаёт wind_direction в метеорологическом смысле: откуда дует ветер.
    Поэтому направление движения — это `wind_from_deg + 180°`.
    """
    if wind_speed_kmh is not None and wind_speed_kmh < 1.0:
        return False
    downwind = (wind_from_deg + 180.0) % 360.0
    target = bearing_deg(fire_lat, fire_lon, place_lat, place_lon)
    return angular_difference(downwind, target) <= tolerance_deg
