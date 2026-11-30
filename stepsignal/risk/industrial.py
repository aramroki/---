# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Список промышленных источников тепла из data/industrial.yaml."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import yaml

from stepsignal.firms.models import FireCluster
from stepsignal.geo import haversine_km

LOG = logging.getLogger(__name__)
DEFAULT_EXCLUSION_RADIUS_KM = 5.0


@dataclass(frozen=True)
class IndustrialSource:
    """Проверенные координаты стационарного источника тепла."""

    lat: float
    lon: float
    radius_km: float = DEFAULT_EXCLUSION_RADIUS_KM
    description: str = ""


def load_industrial(path: Path) -> list[IndustrialSource]:
    """Прочитать конфиг; пустой или отсутствующий файл — пустой список."""
    if not path.exists():
        LOG.warning("Нет файла %s, промфильтр выключен", path.name)
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        LOG.warning("Не удалось прочитать %s: %s", path.name, type(exc).__name__)
        return []

    result: list[IndustrialSource] = []
    for item in data.get("industrial_sources") or []:
        if not isinstance(item, dict) or "lat" not in item or "lon" not in item:
            LOG.warning("Пропущена битая запись в %s", path.name)
            continue
        try:
            result.append(
                IndustrialSource(
                    lat=float(item["lat"]),
                    lon=float(item["lon"]),
                    radius_km=float(item.get("radius_km", DEFAULT_EXCLUSION_RADIUS_KM)),
                    description=str(item.get("description", "")),
                )
            )
        except (TypeError, ValueError):
            LOG.warning("Пропущена битая запись в %s", path.name)
    return result


def is_industrial(cluster: FireCluster, sources: list[IndustrialSource]) -> bool:
    """True, если кластер совпадает с промышленным источником."""
    if cluster.points and any(point.hotspot_type == 2 for point in cluster.points):
        return True
    return any(
        haversine_km(cluster.lat, cluster.lon, source.lat, source.lon) <= source.radius_km
        for source in sources
    )
