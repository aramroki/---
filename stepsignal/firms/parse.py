# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Разбор CSV FIRMS (NRT и архив) в типизированные точки."""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass
from datetime import datetime

from stepsignal.firms.models import FirePoint

LOG = logging.getLogger(__name__)

CONFIDENCE_MAP = {
    "l": "low",
    "n": "nominal",
    "h": "high",
    "low": "low",
    "nominal": "nominal",
    "high": "high",
}


@dataclass(frozen=True)
class ParseResult:
    """Результат разбора: точки и число пропущенных строк."""

    points: list[FirePoint]
    skipped: int


def _float(value: object) -> float | None:
    """Безопасно преобразовать число из CSV."""
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _acq_time(value: object) -> str | None:
    """Привести HHMM/HH:MM/HMM к четырёхзначному HHMM."""
    raw = str(value or "").strip().replace(":", "").replace(" ", "")
    if not raw.isdigit():
        return None
    normalized = raw.zfill(4)
    hour, minute = int(normalized[:2]), int(normalized[2:])
    if hour > 23 or minute > 59:
        return None
    return normalized


def _parse_row(row: dict[str, str], source: str) -> FirePoint | None:
    """Преобразовать одну строку CSV; битую строку пропустить."""
    lat = _float(row.get("latitude"))
    lon = _float(row.get("longitude"))
    acq_time = _acq_time(row.get("acq_time"))
    acq_date = str(row.get("acq_date") or "").strip()
    if lat is None or lon is None or acq_time is None:
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    try:
        datetime.strptime(acq_date, "%Y-%m-%d")
    except ValueError:
        return None

    confidence_raw = str(row.get("confidence") or "").strip().lower()
    type_raw = str(row.get("type") or "").strip()
    hotspot_type = int(type_raw) if type_raw.isdigit() else None

    return FirePoint(
        lat=lat,
        lon=lon,
        acq_date=acq_date,
        acq_time=acq_time,
        satellite=str(row.get("satellite") or "").strip(),
        confidence=CONFIDENCE_MAP.get(confidence_raw, confidence_raw),
        bright_ti4=_float(row.get("bright_ti4")),
        bright_ti5=_float(row.get("bright_ti5")),
        frp=_float(row.get("frp")),
        daynight=str(row.get("daynight") or "").strip() or None,
        source=source,
        hotspot_type=hotspot_type,
    )


def parse_csv(text: str, *, source: str = "") -> ParseResult:
    """Разобрать текст CSV FIRMS.

    Поддерживаются оба варианта заголовка: 14 колонок Area API (с `instrument`)
    и 13 колонок готовых архивных файлов (иногда с колонкой `type`).
    """
    if not text.strip():
        return ParseResult(points=[], skipped=0)

    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    points: list[FirePoint] = []
    skipped = 0
    for raw_row in reader:
        row = {
            str(key).strip().lstrip("\ufeff").lower(): value
            for key, value in raw_row.items()
            if key is not None
        }
        point = _parse_row(row, source)
        if point is None:
            skipped += 1
            continue
        points.append(point)
    if skipped:
        LOG.warning("Пропущено битых строк FIRMS: %s", skipped)
    return ParseResult(points=points, skipped=skipped)
