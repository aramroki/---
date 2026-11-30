# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Сценарии FIRMS: CSV → точки → кластеры, и загрузка через API."""

from __future__ import annotations

from collections.abc import Sequence

from stepsignal.firms.client import FirmsClient
from stepsignal.firms.cluster import DEFAULT_RADIUS_KM, cluster_points
from stepsignal.firms.models import FireCluster, FirePoint
from stepsignal.firms.parse import parse_csv


def clusters_from_points(
    points: Sequence[FirePoint], radius_km: float = DEFAULT_RADIUS_KM
) -> list[FireCluster]:
    """Сгруппировать точки в пожары."""
    return cluster_points(points, radius_km)


def clusters_from_csv(
    text: str, *, source: str = "", radius_km: float = DEFAULT_RADIUS_KM
) -> list[FireCluster]:
    """Разобрать тестовый/архивный CSV и получить кластеры."""
    return clusters_from_points(parse_csv(text, source=source).points, radius_km)


def fetch_clusters(
    client: FirmsClient, *, date: str | None = None, radius_km: float = DEFAULT_RADIUS_KM
) -> list[FireCluster]:
    """Загрузить точки через Area API и сгруппировать их."""
    return clusters_from_points(client.fetch_points(date=date), radius_km)
