# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Добавление реальных недостающих населённых пунктов из CSV в базу (пакетно).

Координаты и названия берутся ТОЛЬКО из предоставленного файла.
Ничего не выдумывается; пустые name_ru/name_kk остаются пустыми.
"""

from __future__ import annotations

import csv
import hashlib
import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

LOG = logging.getLogger(__name__)
REQUIRED_COLUMNS = ("name", "lat", "lon")


@dataclass(frozen=True)
class MergeResult:
    """Сколько записей добавлено/обновлено и сколько пропущено."""

    written: int
    skipped: int


def _source_id(name: str, lat: float, lon: float) -> str:
    """Стабильный идентификатор для ручной записи."""
    digest = hashlib.sha1(f"{name}|{lat:.6f}|{lon:.6f}".encode()).hexdigest()[:12]
    return f"manual/{digest}"


def _to_int(value: str | None) -> int | None:
    """Безопасно прочитать население."""
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def merge_settlements_csv(csv_path: Path, database: Path) -> MergeResult:
    """Добавить/обновить пункты из CSV в существующую SQLite-базу."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Нет CSV: {csv_path}")
    if not database.exists():
        raise FileNotFoundError(f"Сначала постройте базу: {database}")

    text = csv_path.read_text(encoding="utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames is None or not set(REQUIRED_COLUMNS).issubset(reader.fieldnames):
        raise ValueError("Нужны колонки: " + ",".join(REQUIRED_COLUMNS))

    built_at = datetime.now(UTC).isoformat(timespec="seconds")
    written = 0
    skipped = 0
    with sqlite3.connect(database) as connection:
        for row in reader:
            name = str(row.get("name") or "").strip()
            try:
                lat = float(row["lat"])
                lon = float(row["lon"])
            except (TypeError, ValueError, KeyError):
                skipped += 1
                continue
            if not name or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                skipped += 1
                continue
            source_id = _source_id(name, lat, lon)
            connection.execute(
                """INSERT OR REPLACE INTO settlements
                   (source, source_id, place, name, name_ru, name_kk, lat, lon,
                    region, district, population, osm_id, geonames_id, built_at)
                   VALUES ('manual', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?)""",
                (
                    source_id,
                    str(row.get("place") or "village").strip(),
                    name,
                    str(row.get("name_ru") or "").strip() or None,
                    str(row.get("name_kk") or "").strip() or None,
                    lat,
                    lon,
                    str(row.get("region") or "").strip() or None,
                    str(row.get("district") or "").strip() or None,
                    _to_int(row.get("population")),
                    built_at,
                ),
            )
            written += 1
        connection.commit()
    return MergeResult(written=written, skipped=skipped)
