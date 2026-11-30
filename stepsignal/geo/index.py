# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Пространственный индекс активных подписок на BallTree (haversine)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from sklearn.neighbors import BallTree

from stepsignal.geo.distance import EARTH_RADIUS_KM, haversine_km
from stepsignal.storage.repository import SubscriptionView


class SubscriptionIndex:
    """Быстрый поиск подписок в радиусе пожара.

    Запрос идёт по максимальному радиусу подписок, затем каждая кандидатура
    проверяется по её собственному радиусу (10–50 км).
    """

    def __init__(self, subscriptions: Sequence[SubscriptionView]) -> None:
        self._items = list(subscriptions)
        self._tree: BallTree | None = None
        self._max_radius_km = 0.0
        self.rebuild()

    def rebuild(self) -> None:
        """Перестроить индекс после изменения подписок."""
        if not self._items:
            self._tree = None
            self._max_radius_km = 0.0
            return
        points = np.radians(
            np.array([[item.lat, item.lon] for item in self._items], dtype=float)
        )
        self._tree = BallTree(points, metric="haversine")
        self._max_radius_km = max(item.radius_km for item in self._items)

    def near(self, lat: float, lon: float) -> list[SubscriptionView]:
        """Подписки, в чей радиус попадает точка (пожар)."""
        if self._tree is None:
            return []
        query = np.radians(np.array([[lat, lon]], dtype=float))
        radius_rad = self._max_radius_km / EARTH_RADIUS_KM
        indices = self._tree.query_radius(query, r=radius_rad)[0]
        result: list[SubscriptionView] = []
        for index in indices:
            item = self._items[int(index)]
            if haversine_km(lat, lon, item.lat, item.lon) <= item.radius_km:
                result.append(item)
        return result
