# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Экспорт data/settlements.sqlite в SQL для D1 (INSERT OR REPLACE)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT_ROOT / "data" / "settlements.sqlite"
OUTPUT = Path(__file__).resolve().parent.parent / "settlements.sql"


def sql_value(value: object) -> str:
    """Преобразовать значение Python в SQL-литерал."""
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def main() -> None:
    """Write INSERT statements for all settlements."""
    if not SOURCE.exists():
        raise SystemExit(f"Нет базы: {SOURCE}")
    with sqlite3.connect(SOURCE) as connection:
        rows = connection.execute(
            """SELECT id, name, name_ru, name_kk, lat, lon, region, district, place, population
               FROM settlements ORDER BY id"""
        ).fetchall()
    lines = ["-- СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём."]
    for row in rows:
        values = ", ".join(sql_value(value) for value in row)
        lines.append(
            "INSERT OR REPLACE INTO settlements "
            "(id, name, name_ru, name_kk, lat, lon, region, district, place, population) "
            f"VALUES ({values});"
        )
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Экспортировано {len(rows)} пунктов в {OUTPUT}")


if __name__ == "__main__":
    main()
