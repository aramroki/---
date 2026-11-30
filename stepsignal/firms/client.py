# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Клиент NASA FIRMS Area API с буфером по периметру Казахстана.

ВАЖНО: ключ FIRMS_MAP_KEY частью URL. Ни URL, ни сам ключ не попадают в логи —
логируются только источник и номер тайла. Лимит ключа: 5000 транзакций / 10 мин.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Sequence

import httpx

from stepsignal.firms.area import (
    KZ_BBOX,
    BBox,
    expand_bbox_km,
    format_bbox,
    split_bbox,
    within_bbox,
)
from stepsignal.firms.models import FirePoint
from stepsignal.firms.parse import parse_csv

LOG = logging.getLogger(__name__)
BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"


class FirmsClient:
    """Загрузка точек пожаров по всем источникам и тайлам с повторами."""

    def __init__(
        self,
        map_key: str,
        sources: Sequence[str],
        *,
        day_range: int = 1,
        buffer_km: float = 120.0,
        tile_deg: float = 10.0,
        timeout: float = 90.0,
    ) -> None:
        if not map_key or "PLACEHOLDER" in map_key:
            raise ValueError("Укажите реальный FIRMS_MAP_KEY в .env")
        if not 1 <= day_range <= 5:
            raise ValueError("day_range должен быть от 1 до 5")
        self.map_key = map_key
        self.sources = tuple(sources)
        self.day_range = day_range
        self.buffer_km = buffer_km
        self.bbox: BBox = expand_bbox_km(KZ_BBOX, buffer_km)
        self.tiles = split_bbox(self.bbox, tile_deg, tile_deg)
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)

    def __enter__(self) -> FirmsClient:
        """Поддержка `with`."""
        return self

    def __exit__(self, *args: object) -> None:
        """Закрыть HTTP-клиент."""
        self._client.close()

    def _url(self, source: str, tile: BBox, date: str | None) -> str:
        """Построить URL Area API (не логируется!)."""
        parts = [BASE_URL, self.map_key, source, format_bbox(tile), str(self.day_range)]
        if date:
            parts.append(date)
        return "/".join(parts)

    def _get_csv(self, url: str, label: str) -> str | None:
        """Скачать один CSV с повтором при 429/5xx и сетевых ошибках."""
        for attempt in range(1, 4):
            delay = float(min(2**attempt, 30))
            try:
                response = self._client.get(url)
                if response.status_code == 200:
                    if not response.text.strip():
                        LOG.warning("FIRMS: пустой CSV (%s)", label)
                        return None
                    return response.text
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after else delay
                    LOG.warning(
                        "FIRMS: HTTP %s (%s), повтор %s/3 через %.1f с",
                        response.status_code,
                        label,
                        attempt,
                        delay,
                    )
                else:
                    LOG.warning("FIRMS: HTTP %s (%s)", response.status_code, label)
                    return None
            except (httpx.HTTPError, OSError) as exc:
                LOG.warning("FIRMS: сеть (%s): %s", label, type(exc).__name__)
            time.sleep(delay)
        LOG.warning("FIRMS: не удалось скачать %s", label)
        return None

    def fetch_points(self, *, date: str | None = None) -> list[FirePoint]:
        """Загрузить все точки FIRMS в расширенном прямоугольнике."""
        seen: set[tuple[float, float, str, str, str]] = set()
        result: list[FirePoint] = []
        total = len(self.sources) * len(self.tiles)
        done = 0
        for source in self.sources:
            for tile in self.tiles:
                done += 1
                label = f"{source} тайл {done}/{total}"
                text = self._get_csv(self._url(source, tile, date), label)
                if text is None:
                    continue
                parsed = parse_csv(text, source=source)
                for point in parsed.points:
                    if not within_bbox(point.lat, point.lon, self.bbox):
                        continue
                    if point.dedupe_key in seen:
                        continue
                    seen.add(point.dedupe_key)
                    result.append(point)
        LOG.info("FIRMS: загружено уникальных точек: %s", len(result))
        return result
