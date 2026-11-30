# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Шаг 2: собрать data/settlements.sqlite из OSM (Overpass) и GeoNames.

Пример:
    python scripts/build_settlements.py
    python scripts/build_settlements.py --refresh
"""

from __future__ import annotations

import argparse
import logging

from stepsignal.settlements.build import PROJECT_ROOT, build_database, print_stats


def main() -> None:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "settlements.sqlite",
        help="путь к SQLite-базе (по умолчанию data/settlements.sqlite)",
    )
    parser.add_argument(
        "--cache-dir",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "sources",
        help="каталог кэша загрузок",
    )
    parser.add_argument(
        "--report",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "settlements" / "build_report.json",
        help="куда записать статистику JSON",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="игнорировать кэш и скачать данные заново",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    stats = build_database(
        output=args.output,
        cache_dir=args.cache_dir,
        report=args.report,
        refresh=args.refresh,
    )
    print_stats(stats)


if __name__ == "__main__":
    main()
