# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Прямоугольник Казахстана с буфером и разбиение на запросы FIRMS."""

from __future__ import annotations

import math
from typing import TypeAlias

BBox: TypeAlias = tuple[float, float, float, float]  # west, south, east, north

# Грубый прямоугольник, покрывающий территорию Казахстана. Используется только
# как граница запроса, не как источник координат населённых пунктов.
KZ_BBOX: BBox = (46.0, 40.0, 88.0, 56.0)
EARTH_KM_PER_DEG = 111.32


def expand_bbox_km(bbox: BBox, buffer_km: float) -> BBox:
    """Расширить прямоугольник на буфер в километарах по всем сторонам."""
    west, south, east, north = bbox
    mean_lat = (south + north) / 2
    lat_delta = buffer_km / EARTH_KM_PER_DEG
    lon_scale = max(math.cos(math.radians(mean_lat)), 0.2)
    lon_delta = buffer_km / (EARTH_KM_PER_DEG * lon_scale)
    return (
        max(-180.0, west - lon_delta),
        max(-90.0, south - lat_delta),
        min(180.0, east + lon_delta),
        min(90.0, north + lat_delta),
    )


def split_bbox(bbox: BBox, max_lat_deg: float = 10.0, max_lon_deg: float = 10.0) -> list[BBox]:
    """Разбить большой прямоугольник на тайлы для запросов к Area API."""
    west, south, east, north = bbox
    tiles: list[BBox] = []
    lat = south
    while lat < north:
        next_lat = min(lat + max_lat_deg, north)
        lon = west
        while lon < east:
            next_lon = min(lon + max_lon_deg, east)
            tiles.append((lon, lat, next_lon, next_lat))
            lon = next_lon
        lat = next_lat
    return tiles


def format_bbox(bbox: BBox) -> str:
    """Формат Area API: west,south,east,north."""
    return ",".join(f"{value:.4f}" for value in bbox)


def within_bbox(lat: float, lon: float, bbox: BBox) -> bool:
    """Проверить, попадает ли точка в прямоугольник."""
    west, south, east, north = bbox
    return south <= lat <= north and west <= lon <= east
