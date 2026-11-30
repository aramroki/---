# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Снимок погоды в центре кластера пожара."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class WeatherSnapshot:
    """Ветер и влажность в одну засечку (Open-Meteo, UTC)."""

    lat: float
    lon: float
    wind_speed_kmh: float
    wind_direction_from_deg: float  # метеорологическое направление: откуда дует
    relative_humidity_pct: float
    observed_at: str | None  # время из поля current.time
    fetched_at: datetime

    @property
    def wind_direction_to_deg(self) -> float:
        """Куда дует ветер (для сопоставления с азимутом пожара → места)."""
        return (self.wind_direction_from_deg + 180.0) % 360.0

    @classmethod
    def now(
        cls,
        *,
        lat: float,
        lon: float,
        wind_speed_kmh: float,
        wind_direction_from_deg: float,
        relative_humidity_pct: float,
        observed_at: str | None = None,
    ) -> WeatherSnapshot:
        """Создать снимок с текущим временем получения."""
        return cls(
            lat=lat,
            lon=lon,
            wind_speed_kmh=wind_speed_kmh,
            wind_direction_from_deg=wind_direction_from_deg,
            relative_humidity_pct=relative_humidity_pct,
            observed_at=observed_at,
            fetched_at=datetime.now(UTC),
        )
