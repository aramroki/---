# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Историческая погода Open-Meteo Archive для backtest (по дате и точке)."""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any

import httpx

from stepsignal.weather.models import WeatherSnapshot

LOG = logging.getLogger(__name__)
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


class WeatherArchiveClient:
    """Погода на дату засечки спутника с кэшем по ячейке и дню."""

    def __init__(self, *, grid_deg: float = 0.5, timeout: float = 30.0) -> None:
        self.grid_deg = grid_deg
        self._cache: dict[tuple[float, float, str], WeatherSnapshot | None] = {}
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)

    def __enter__(self) -> WeatherArchiveClient:
        """Поддержка `with`."""
        return self

    def __exit__(self, *args: object) -> None:
        """Закрыть HTTP-клиент."""
        self._client.close()

    def _key(self, lat: float, lon: float, acquired: datetime) -> tuple[float, float, str]:
        """Ключ кэша: ячейка сетки и дата (UTC)."""
        step = self.grid_deg
        return (
            round(round(lat / step) * step, 3),
            round(round(lon / step) * step, 3),
            acquired.date().isoformat(),
        )

    def get(self, lat: float, lon: float, acquired: datetime) -> WeatherSnapshot | None:
        """Ближайший по времени час погоды для точки и даты."""
        key = self._key(lat, lon, acquired)
        if key in self._cache:
            return self._cache[key]

        params = {
            "latitude": f"{key[0]:.3f}",
            "longitude": f"{key[1]:.3f}",
            "start_date": key[2],
            "end_date": key[2],
            "hourly": "wind_speed_10m,wind_direction_10m,relative_humidity_2m",
            "wind_speed_unit": "kmh",
            "timezone": "UTC",
        }
        payload: Any = None
        for attempt in range(1, 4):
            delay = float(min(2**attempt, 30))
            try:
                response = self._client.get(ARCHIVE_URL, params=params)
                if response.status_code == 200:
                    payload = response.json()
                    break
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after else delay
                    LOG.warning(
                        "Archive API: HTTP %s, повтор %s/3", response.status_code, attempt
                    )
                else:
                    LOG.warning("Archive API: HTTP %s", response.status_code)
                    self._cache[key] = None
                    return None
            except (httpx.HTTPError, OSError, ValueError) as exc:
                LOG.warning("Archive API: %s, повтор %s/3", type(exc).__name__, attempt)
            time.sleep(delay)
        if not isinstance(payload, dict) or payload.get("error"):
            self._cache[key] = None
            return None

        hourly = payload.get("hourly") or {}
        times = hourly.get("time") or []
        speeds = hourly.get("wind_speed_10m") or []
        directions = hourly.get("wind_direction_10m") or []
        humidities = hourly.get("relative_humidity_2m") or []
        if not times:
            self._cache[key] = None
            return None

        acquired_naive = acquired.replace(tzinfo=None)
        target = acquired_naive.replace(minute=0, second=0, microsecond=0)
        index = min(range(len(times)), key=lambda i: abs(_parse_hour(times[i]) - target))
        if (
            speeds[index] is None
            or directions[index] is None
            or humidities[index] is None
        ):
            self._cache[key] = None
            return None
        snapshot = WeatherSnapshot.now(
            lat=lat,
            lon=lon,
            wind_speed_kmh=float(speeds[index]),
            wind_direction_from_deg=float(directions[index]),
            relative_humidity_pct=float(humidities[index]),
            observed_at=times[index],
        )
        self._cache[key] = snapshot
        return snapshot


def _parse_hour(value: str) -> datetime:
    """Разобрать час из Archive API ('2026-06-15T09:00')."""
    return datetime.strptime(str(value)[:13], "%Y-%m-%dT%H")
