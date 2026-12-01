# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Загрузка и склейка тайлов OpenStreetMap для статичной карты подписки."""

from __future__ import annotations

import io
import logging
import math

import httpx
from PIL import Image

LOG = logging.getLogger(__name__)
TILE_SIZE = 256
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
USER_AGENT = "StepSignal/0.2 (https://github.com/aramroki/---)"
MAX_TILES_PER_MAP = 36


def global_pixel(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    """Глобальные пиксельные координаты точки на заданном zoom."""
    scale = 2.0**zoom
    x = (lon + 180.0) / 360.0 * scale * TILE_SIZE
    lat_rad = math.radians(lat)
    y = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * scale * TILE_SIZE
    return x, y


class TileClient:
    """Клиент тайлов с маленьким in-memory кэшем."""

    def __init__(self, *, timeout: float = 20.0) -> None:
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)
        self._cache: dict[tuple[int, int, int], Image.Image] = {}

    def __enter__(self) -> TileClient:
        """Поддержка `with`."""
        return self

    def close(self) -> None:
        """Закрыть HTTP-клиент."""
        self._client.close()

    def __exit__(self, *args: object) -> None:
        """Закрыть HTTP-клиент."""
        self.close()

    def get(self, zoom: int, x: int, y: int) -> Image.Image:
        """Скачать и вернуть один тайл как RGB-изображение."""
        key = (zoom, x, y)
        if key in self._cache:
            return self._cache[key]
        if zoom_tile_count(zoom, x, y) < 0:
            raise ValueError("Некорректные координаты тайла")
        url = TILE_URL.format(z=zoom, x=x, y=y)
        response = self._client.get(url, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
        self._cache[key] = image
        return image


def zoom_tile_count(zoom: int, x: int, y: int) -> int:
    """Проверка, что индексы тайлов попадают в пределы zoom."""
    limit = 2**zoom
    if 0 <= x < limit and 0 <= y < limit:
        return y * limit + x
    return -1


def stitch(
    center_lat: float, center_lon: float, zoom: int, size: int, client: TileClient
) -> Image.Image:
    """Собрать квадратное изображение size×size из тайлов вокруг точки."""
    cx, cy = global_pixel(center_lat, center_lon, zoom)
    left, top = cx - size / 2, cy - size / 2
    x0, x1 = math.floor(left / TILE_SIZE), math.floor((left + size) / TILE_SIZE)
    y0, y1 = math.floor(top / TILE_SIZE), math.floor((top + size) / TILE_SIZE)
    if (x1 - x0 + 1) * (y1 - y0 + 1) > MAX_TILES_PER_MAP:
        raise ValueError("Слишком много тайлов для одной карты")

    canvas = Image.new("RGB", (size, size), (240, 240, 240))
    for tile_x in range(x0, x1 + 1):
        for tile_y in range(y0, y1 + 1):
            if tile_x < 0 or tile_y < 0 or tile_x >= 2**zoom or tile_y >= 2**zoom:
                continue
            tile = client.get(zoom, tile_x, tile_y)
            canvas.paste(
                tile,
                (
                    int(tile_x * TILE_SIZE - left),
                    int(tile_y * TILE_SIZE - top),
                ),
            )
    return canvas
