# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Шаг 8: проигрывание архива FIRMS и табель точности.

Архив: CSV NASA FIRMS Archive в data/archive/ (можно несколько).
Пилотные места: data/pilot.yaml. Размеченная истина (опционально):
data/archive/truth.csv с колонками cluster_id,place,actual_threat,observed_hours.

Без архива/пилотов создаются пустые CSV-отчёты с заголовками — без выдуманных цифр.
"""

from __future__ import annotations

import argparse
import logging

from stepsignal.config import PROJECT_ROOT, Settings
from stepsignal.stats.backtest import run_backtest
from stepsignal.stats.report import write_empty_report, write_report
from stepsignal.weather.archive import WeatherArchiveClient


def main() -> int:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "results",
        help="каталог для CSV и графиков",
    )
    parser.add_argument(
        "--truth",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "archive" / "truth.csv",
        help="размеченная истина (если есть)",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    settings = Settings.from_env(require_bot_token=False)
    archive_dir = PROJECT_ROOT / "data" / "archive"
    archives = sorted(
        path for path in archive_dir.glob("*.csv") if path.name != "truth.csv"
    )
    pilots = PROJECT_ROOT / "data" / "pilot.yaml"

    if not archives or not pilots.exists():
        write_empty_report(args.output)
        print("Backtest не выполнен: нет архива FIRMS и/или файла пилотных мест.")
        print("Созданы пустые CSV с заголовками в", args.output)
        return 0

    with WeatherArchiveClient() as weather:
        rows, summaries = run_backtest(
            archives,
            pilots,
            settings=settings,
            output_dir=args.output,
            weather_lookup=weather,
            ground_truth_path=args.truth,
            industrial_path=PROJECT_ROOT / "data" / "industrial.yaml",
        )
    write_report(args.output, rows, summaries)
    print("Backtest завершён. Строк:", len(rows), "Мест в сводке:", len(summaries))
    print("Отчёты:", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
