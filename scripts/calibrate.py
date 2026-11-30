# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Шаг 7: подбор коэффициентов скорости распространения по архивным случаям.

Вход: CSV с колонками distance_km,wind_kmh,humidity_pct,fuel_type,observed_hours.
Без файла калибровка НЕ выполняется — результаты не выдумываются.
"""

from __future__ import annotations

import argparse

from stepsignal.config import PROJECT_ROOT
from stepsignal.spread.calibration import run_calibration


def main() -> int:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "calibration_cases.csv",
        help="CSV с размеченными случаями",
    )
    parser.add_argument(
        "--output",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "calibrated_params.json",
        help="куда записать подобранные параметры",
    )
    args = parser.parse_args()

    if not args.input.exists():
        print("Нет файла с размеченными случаями:", args.input)
        print("Нужны колонки: distance_km,wind_kmh,humidity_pct,fuel_type,observed_hours")
        print("Калибровка не выполнена — выдуманные коэффициенты не создаются.")
        return 1

    report = run_calibration(args.input, args.output)
    print("Случаев:", report["cases"])
    print("Средняя относительная ошибка:", report["mean_relative_error"])
    print("Параметры записаны в:", args.output)
    print("WARNING:", report["warning"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
