# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты поиска по названию и ближайшим координатам."""

import sqlite3
from pathlib import Path

from stepsignal.settlements.search import nearest_places, search_by_name

SCHEMA = """
CREATE TABLE settlements (
    id INTEGER PRIMARY KEY,
    name TEXT, name_ru TEXT, name_kk TEXT,
    lat REAL, lon REAL, region TEXT, district TEXT, place TEXT
);
"""


def _database(tmp_path: Path) -> Path:
    """Небольшая тестовая база с реальными по смыслу, но тестовыми записями."""
    path = tmp_path / "test_settlements.sqlite"
    with sqlite3.connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            """INSERT INTO settlements
               (id, name, name_ru, name_kk, lat, lon, region, district, place)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (1, "Almaty", "Алматы", "Алматы", 43.24, 76.95, "Almaty", None, "city"),
                (2, "Almaty", "Алматы", "Алматы", 49.57, 72.67, "Karaganda", None, "village"),
                (3, "Saryan", "Сарыан", "Сарыан", 49.50, 75.00, "Karaganda", None, "village"),
            ],
        )
        connection.commit()
    return path


def test_search_by_russian_and_kazakh_names(tmp_path: Path) -> None:
    """Поиск находит по name_ru и name_kk и показывает область."""
    database = _database(tmp_path)
    by_ru = search_by_name(database, "Алматы")
    by_kk = search_by_name(database, "Алматы")
    assert [place.id for place in by_ru] == [1, 2]
    assert [place.id for place in by_kk] == [1, 2]
    assert {place.region for place in by_ru} == {"Almaty", "Karaganda"}


def test_search_is_case_insensitive_and_limited(tmp_path: Path) -> None:
    """Регистр не важен, число результатов ограничено."""
    database = _database(tmp_path)
    assert [place.id for place in search_by_name(database, "алматы", limit=1)] == [1]
    assert search_by_name(database, "нет такого") == []
    assert search_by_name(database, "   ") == []


def test_nearest_places(tmp_path: Path) -> None:
    """Ближайший пункт определяется по гаверсинусу."""
    database = _database(tmp_path)
    results = nearest_places(database, 49.51, 75.01)
    assert results[0].id == 3
    assert results[-1].id in {1, 2}
