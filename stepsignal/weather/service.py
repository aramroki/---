# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Погода для центров кластеров пожаров (одна упаковка запросов)."""

from __future__ import annotations

from collections.abc import Sequence

from stepsignal.firms.models import FireCluster
from stepsignal.weather.client import WeatherClient
from stepsignal.weather.models import WeatherSnapshot


def weather_for_clusters(
    client: WeatherClient, clusters: Sequence[FireCluster]
) -> dict[str, WeatherSnapshot]:
    """Вернуть погоду по cluster_id, запросив погоду только для центров."""
    weather = client.get_many([(cluster.lat, cluster.lon) for cluster in clusters])
    result: dict[str, WeatherSnapshot] = {}
    for cluster in clusters:
        snapshot = weather.get((cluster.lat, cluster.lon))
        if snapshot is not None:
            result[cluster.cluster_id] = snapshot
    return result
