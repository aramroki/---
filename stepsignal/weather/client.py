# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Клиент Open-Meteo: пакетные запросы по центрам кластеров и кэш на 30–60 мин.

Лимиты бесплатного тарифа: 600 вызовов/мин, 5000/час, 10000/день,
300000/месяц, только некоммерческое использование. Ключ не нужен.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from stepsignal.weather.models import WeatherSnapshot

LOG = logging.getLogger(__name__)
API_URL = "https://api.open-meteo.com/v1/forecast"
CURRENT_VARIABLES = "wind_speed_10m,wind_direction_10m,relative_humidity_2m"
Coordinates = tuple[float, float]


class WeatherClient:
    """Группирует координаты по сетке, кэширует ответы и ловит ошибки API."""

    def __init__(
        self,
        *,
        cache_minutes: float = 45.0,
        grid_deg: float = 0.2,
        timeout: float = 30.0,
    ) -> None:
        self.cache_minutes = cache_minutes
        self.grid_deg = grid_deg
        self._cache: dict[Coordinates, tuple[datetime, WeatherSnapshot]] = {}
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)

    def __enter__(self) -> WeatherClient:
        """Поддержка `with`."""
        return self

    def __exit__(self, *args: object) -> None:
        """Закрыть HTTP-клиент."""
        self._client.close()

    def _group_key(self, lat: float, lon: float) -> Coordinates:
        """Привести координаты к центру ячейки сетки (группировка запросов)."""
        step = self.grid_deg
        return (
            round(round(lat / step) * step, 4),
            round(round(lon / step) * step, 4),
        )

    def _cached(self, key: Coordinates) -> WeatherSnapshot | None:
        """Вернуть не просроченный снимок из кэша."""
        entry = self._cache.get(key)
        if entry is None:
            return None
        fetched_at, snapshot = entry
        if datetime.now(UTC) - fetched_at > timedelta(minutes=self.cache_minutes):
            self._cache.pop(key, None)
            return None
        return snapshot

    def _fetch(self, keys: Sequence[Coordinates]) -> dict[Coordinates, WeatherSnapshot]:
        """Один пакетный запрос Open-Meteo для нескольких центров."""
        if not keys:
            return {}
        params = {
            "latitude": ",".join(f"{lat:.4f}" for lat, _ in keys),
            "longitude": ",".join(f"{lon:.4f}" for _, lon in keys),
            "current": CURRENT_VARIABLES,
            "wind_speed_unit": "kmh",
            "timezone": "UTC",
            "forecast_days": "1",
        }
        payload: Any = None
        for attempt in range(1, 4):
            delay = float(min(2**attempt, 30))
            try:
                response = self._client.get(API_URL, params=params)
                if response.status_code == 200:
                    payload = response.json()
                    break
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after else delay
                    LOG.warning(
                        "Open-Meteo: HTTP %s, повтор %s/3 через %.1f с",
                        response.status_code,
                        attempt,
                        delay,
                    )
                else:
                    LOG.warning("Open-Meteo: HTTP %s", response.status_code)
                    return {}
            except (httpx.HTTPError, OSError, ValueError) as exc:
                LOG.warning("Open-Meteo: ошибка %s, повтор %s/3", type(exc).__name__, attempt)
            time.sleep(delay)
        if payload is None:
            LOG.warning("Open-Meteo: не удалось получить погоду")
            return {}
        if isinstance(payload, dict) and payload.get("error"):
            LOG.warning("Open-Meteo: ошибка в ответе: %s", str(payload.get("reason"))[:120])
            return {}

        entries = payload if isinstance(payload, list) else [payload]
        result: dict[Coordinates, WeatherSnapshot] = {}
        for index, key in enumerate(keys):
            if index >= len(entries) or not isinstance(entries[index], dict):
                continue
            current = entries[index].get("current") or {}
            speed = current.get("wind_speed_10m")
            direction = current.get("wind_direction_10m")
            humidity = current.get("relative_humidity_2m")
            if speed is None or direction is None or humidity is None:
                LOG.warning("Open-Meteo: пропущено значение погоды для %s", key)
                continue
            try:
                snapshot = WeatherSnapshot.now(
                    lat=key[0],
                    lon=key[1],
                    wind_speed_kmh=float(speed),
                    wind_direction_from_deg=float(direction),
                    relative_humidity_pct=float(humidity),
                    observed_at=current.get("time"),
                )
            except (TypeError, ValueError):
                LOG.warning("Open-Meteo: битое значение погоды для %s", key)
                continue
            result[key] = snapshot
        LOG.info("Open-Meteo: 1 запрос на %s точек", len(keys))
        return result

    def get_many(self, centers: Sequence[Coordinates]) -> dict[Coordinates, WeatherSnapshot]:
        """Погода для списка координат с группировкой и кэшем.

        Возвращает снимок для каждой исходной координаты, у которой удалось
        получить данные. При ошибке API просто отсутствует ключ в результате.
        """
        groups: dict[Coordinates, list[Coordinates]] = {}
        for center in centers:
            groups.setdefault(self._group_key(*center), []).append(center)

        fresh: dict[Coordinates, WeatherSnapshot] = {}
        missing: list[Coordinates] = []
        for key in groups:
            snapshot = self._cached(key)
            if snapshot is not None:
                fresh[key] = snapshot
            else:
                missing.append(key)

        fetched = self._fetch(missing)
        now = datetime.now(UTC)
        for key, snapshot in fetched.items():
            self._cache[key] = (now, snapshot)
        fresh.update(fetched)

        return {
            center: fresh[key]
            for key, members in groups.items()
            if (snapshot := fresh.get(key)) is not None
            for center in members
        }

    def get(self, lat: float, lon: float) -> WeatherSnapshot | None:
        """Погода для одной точки."""
        return self.get_many([(lat, lon)]).get((lat, lon))
