# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Импорт пилотных мест, архива FIRMS и разметки в SQL для D1.

Ничего не выдумывает: читает только реальные файлы пользователя.
"""

from __future__ import annotations

import csv
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent.parent / "import_data.sql"


def value(item: object) -> str:
    """Преобразовать значение в SQL-литерал."""
    if item is None or item == "":
        return "NULL"
    if isinstance(item, bool):
        return "1" if item else "0"
    if isinstance(item, (int, float)):
        return str(item)
    return "'" + str(item).replace("'", "''") + "'"


def main() -> None:
    """Собрать SQL из pilot.yaml, archive/*.csv и truth.csv."""
    lines = ["-- СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём."]

    pilots_path = ROOT / "data" / "pilot.yaml"
    if pilots_path.exists():
        data = yaml.safe_load(pilots_path.read_text(encoding="utf-8")) or {}
        for item in data.get("pilot_settlements") or []:
            lines.append(
                "INSERT OR REPLACE INTO pilot_places "
                "(name, region, district, lat, lon, radius_km) VALUES ("
                + ", ".join(
                    [
                        value(item.get("name")),
                        value(item.get("region")),
                        value(item.get("district")),
                        value(item.get("lat")),
                        value(item.get("lon")),
                        value(item.get("radius_km", 25)),
                    ]
                )
                + ");"
            )

    archive_dir = ROOT / "data" / "archive"
    if archive_dir.exists():
        for path in sorted(archive_dir.glob("*.csv")):
            if path.name == "truth.csv":
                continue
            with path.open(encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    try:
                        lat = float(row.get("latitude", ""))
                        lon = float(row.get("longitude", ""))
                    except ValueError:
                        continue
                    raw_type = row.get("type", "")
                    hotspot_type = int(float(raw_type)) if raw_type else None
                    lines.append(
                        "INSERT INTO archive_fires "
                        "(lat, lon, acq_date, acq_time, satellite, frp, hotspot_type) VALUES ("
                        + ", ".join(
                            [
                                str(lat),
                                str(lon),
                                value(row.get("acq_date")),
                                value(str(row.get("acq_time", "")).zfill(4)),
                                value(row.get("satellite")),
                                value(row.get("frp") or None),
                                value(hotspot_type),
                            ]
                        )
                        + ");"
                    )

    truth_path = archive_dir / "truth.csv"
    if truth_path.exists():
        with truth_path.open(encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                threat = str(row.get("actual_threat", "")).strip().lower() == "true"
                lines.append(
                    "INSERT OR REPLACE INTO ground_truth "
                    "(cluster_id, place, actual_threat, observed_hours) VALUES ("
                    + ", ".join(
                        [
                            value(row.get("cluster_id")),
                            value(row.get("place")),
                            value(threat),
                            value(row.get("observed_hours") or None),
                        ]
                    )
                    + ");"
                )

    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SQL-запросов: {len(lines) - 1}. Файл: {OUTPUT}")


if __name__ == "__main__":
    main()
