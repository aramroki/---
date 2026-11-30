# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты пакетного добавления реальных сёл из CSV."""

from pathlib import Path

import pytest

from stepsignal.settlements.build import write_database
from stepsignal.settlements.merge import merge_settlements_csv


def _database(tmp_path: Path) -> Path:
    """Минимальная база с одной существующей записью."""
    path = tmp_path / "settlements.sqlite"
    write_database([], path)
    return path


def test_merge_adds_and_skips_bad_rows(tmp_path: Path) -> None:
    """Реальные строки добавляются, битые координаты пропускаются."""
    database = _database(tmp_path)
    csv_path = tmp_path / "missing.csv"
    csv_path.write_text(
        "name,name_ru,name_kk,lat,lon,region,district,place,population\n"
        "Новый аул,Новый аул,,49.5,75.0,Караганда,Район,hamlet,120\n"
        "Битый,,,,нет,75.0,,,,\n",
        encoding="utf-8",
    )
    result = merge_settlements_csv(csv_path, database)
    assert result.written == 1
    assert result.skipped == 1
    assert result.written == 1


def test_merge_is_idempotent(tmp_path: Path) -> None:
    """Повторный импорт той же строки не создаёт дубль."""
    database = _database(tmp_path)
    csv_path = tmp_path / "missing.csv"
    csv_path.write_text(
        "name,lat,lon\nАул,49.5,75.0\n",
        encoding="utf-8",
    )
    merge_settlements_csv(csv_path, database)
    second = merge_settlements_csv(csv_path, database)

    import sqlite3

    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE source = 'manual'"
        ).fetchone()[0]
    assert count == 1
    assert second.written == 1


def test_missing_files_raise(tmp_path: Path) -> None:
    """Без CSV или базы скрипт не выдумывает данные."""
    with pytest.raises(FileNotFoundError):
        merge_settlements_csv(tmp_path / "нет.csv", tmp_path / "нет.sqlite")
