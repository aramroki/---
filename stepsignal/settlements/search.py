# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Поиск населённого пункта по названию и ближайших по координатам."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from stepsignal.geo import haversine_km

_COLUMNS = "id, name, name_ru, name_kk, lat, lon, region, district, place"


@dataclass(frozen=True)
class PlaceMatch:
    """Найденный населённый пункт."""

    id: int
    name: str
    name_ru: str | None
    name_kk: str | None
    lat: float
    lon: float
    region: str | None
    district: str | None
    place: str

    def label(self, *, max_length: int = 62) -> str:
        """Подпись для кнопки: название, область и район (если есть)."""
        region = self.region or "—"
        district = self.district or "—"
        text = f"{self.name} ({region}, {district})"
        return text if len(text) <= max_length else text[: max_length - 1] + "…"


def _row_to_place(row: sqlite3.Row) -> PlaceMatch:
    """Преобразовать строку SQLite в PlaceMatch."""
    return PlaceMatch(
        id=int(row["id"]),
        name=str(row["name"]),
        name_ru=row["name_ru"] or None,
        name_kk=row["name_kk"] or None,
        lat=float(row["lat"]),
        lon=float(row["lon"]),
        region=row["region"] or None,
        district=row["district"] or None,
        place=str(row["place"]),
    )


def search_by_name(database: Path, query: str, limit: int = 10) -> list[PlaceMatch]:
    """Найти пункты по названию на русском или казахском (и по основному имени)."""
    needle = query.strip().casefold()
    if not needle or not database.exists():
        return []
    # SQLite LOWER() не понимает кириллицу, поэтому фильтруем в Python.
    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(f"SELECT {_COLUMNS} FROM settlements").fetchall()

    matches: list[tuple[int, sqlite3.Row]] = []
    for row in rows:
        names = tuple(
            str(row[key]).casefold()
            for key in ("name", "name_ru", "name_kk")
            if row[key]
        )
        if any(needle in name for name in names):
            exact = 0 if needle in names else 1
            matches.append((exact, row))
    matches.sort(key=lambda item: (item[0], str(item[1]["name"])))
    return [_row_to_place(row) for _, row in matches[:limit]]


def nearest_places(database: Path, lat: float, lon: float, limit: int = 5) -> list[PlaceMatch]:
    """Найти ближайшие к точке пункты из базы."""
    if not database.exists():
        return []
    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(f"SELECT {_COLUMNS} FROM settlements").fetchall()

    places = [_row_to_place(row) for row in rows]
    places.sort(key=lambda place: haversine_km(lat, lon, place.lat, place.lon))
    return places[:limit]
