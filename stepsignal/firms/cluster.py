# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Кластеризация соседних точек FIRMS в один пожар (чтобы не слать дубли)."""

from __future__ import annotations

import math
from collections.abc import Sequence

from stepsignal.firms.models import FireCluster, FirePoint
from stepsignal.geo import haversine_km

DEFAULT_RADIUS_KM = 5.0


def _cell(lat: float, lon: float, size: float) -> tuple[int, int]:
    """Индекс ячейки решётки."""
    return math.floor(lat / size), math.floor(lon / size)


def cluster_points(
    points: Sequence[FirePoint], radius_km: float = DEFAULT_RADIUS_KM
) -> list[FireCluster]:
    """Объединить точки ближе radius_km в один кластер.

    Решётка ускоряет поиск соседей; поиск идёт только по соседним ячейкам.
    """
    if not points:
        return []

    parent = list(range(len(points)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    cell_size = radius_km / (111.0 * 0.55)  # запас на широтах Казахстана
    grid: dict[tuple[int, int], list[int]] = {}
    for index, point in enumerate(points):
        key = _cell(point.lat, point.lon, cell_size)
        cell_lat, cell_lon = key
        for d_lat in range(-2, 3):
            for d_lon in range(-2, 3):
                for other in grid.get((cell_lat + d_lat, cell_lon + d_lon), ()):
                    neighbour = points[other]
                    if haversine_km(
                        point.lat, point.lon, neighbour.lat, neighbour.lon
                    ) <= radius_km:
                        union(index, other)
        grid.setdefault(key, []).append(index)

    groups: dict[int, list[int]] = {}
    for index in range(len(points)):
        groups.setdefault(find(index), []).append(index)

    clusters: list[FireCluster] = []
    for indexes in groups.values():
        members = tuple(points[index] for index in indexes)
        lat = sum(point.lat for point in members) / len(members)
        lon = sum(point.lon for point in members) / len(members)
        acquired = min(point.acquired_utc for point in members)
        frp_values = [point.frp for point in members if point.frp is not None]
        cluster_id = f"{acquired:%Y%m%dT%H%M}Z-{lat:.3f}-{lon:.3f}"
        clusters.append(
            FireCluster(
                cluster_id=cluster_id,
                lat=lat,
                lon=lon,
                points=members,
                acquired_utc=acquired,
                max_frp=max(frp_values) if frp_values else None,
                source=members[0].source,
            )
        )
    clusters.sort(key=lambda cluster: (cluster.acquired_utc, cluster.cluster_id))
    return clusters
