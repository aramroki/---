# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Добавить в базу недостающие сёла из проверенного CSV.

Колонки: name,lat,lon (обязательно); name_ru,name_kk,region,district,place,population —
необязательно. Пустые языковые поля не заполняются «на глаз».
"""

from __future__ import annotations

import argparse

from stepsignal.config import PROJECT_ROOT
from stepsignal.settlements.merge import merge_settlements_csv


def main() -> int:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=lambda value: PROJECT_ROOT / value, help="путь к CSV")
    parser.add_argument(
        "--database",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "settlements.sqlite",
        help="база населённых пунктов",
    )
    args = parser.parse_args()
    result = merge_settlements_csv(args.csv, args.database)
    print(f"Добавлено/обновлено: {result.written}, пропущено: {result.skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
