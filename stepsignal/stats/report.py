# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Запись CSV-отчётов, графиков и чтение табеля для команды /stats."""

from __future__ import annotations

import csv
import logging
from collections.abc import Sequence
from pathlib import Path

from stepsignal.stats.models import BacktestRow, BacktestSummary

LOG = logging.getLogger(__name__)
ROW_HEADER = [
    "scope",
    "place",
    "cluster_id",
    "acquired_utc",
    "decision",
    "distance_km",
    "predicted_min_h",
    "predicted_max_h",
    "observed_h",
    "delay_h",
]
SUMMARY_HEADER = [
    "scope",
    "place",
    "candidates",
    "alerts",
    "suppressed_night",
    "suppressed_industrial",
    "suppressed_wind",
    "suppressed_no_weather",
    "false_alarms",
    "misses",
    "median_delay_h",
    "time_error_h",
    "note",
]


def write_csv(path: Path, header: list[str], rows: Sequence[Sequence[object]]) -> None:
    """Записать CSV в UTF-8 с BOM (удобно открывать в Excel)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def write_empty_report(output_dir: Path) -> None:
    """Создать отчёты с заголовками, но без выдуманных результатов."""
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "backtest_rows.csv", ROW_HEADER, [])
    write_csv(output_dir / "backtest_summary.csv", SUMMARY_HEADER, [])
    (output_dir / "STATUS.txt").write_text(
        "Backtest не выполнялся: нет архива FIRMS и/или пилотных мест.\n"
        "Положите архив в data/archive/ и заполните data/pilot.yaml.\n",
        encoding="utf-8",
    )


def write_report(
    output_dir: Path, rows: list[BacktestRow], summaries: list[BacktestSummary]
) -> None:
    """Записать CSV и (если есть данные) два графика matplotlib."""
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "backtest_rows.csv", ROW_HEADER, [row.as_csv_row() for row in rows])
    write_csv(
        output_dir / "backtest_summary.csv",
        SUMMARY_HEADER,
        [item.as_csv_row() for item in summaries],
    )
    (output_dir / "STATUS.txt").write_text(
        "Backtest выполнен. См. backtest_summary.csv. "
        "Колонки false_alarms/misses пусты без размеченной истины.\n",
        encoding="utf-8",
    )
    if not summaries:
        LOG.info("Нет данных для графиков")
        return
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        LOG.warning("matplotlib не установлен, графики пропущены")
        return

    labels = [f"{item.scope}:{item.place}" for item in summaries]
    alerts = [item.alerts for item in summaries]
    candidates = [item.candidates for item in summaries]
    fig, axis = plt.subplots(figsize=(10, 5))
    axis.bar(labels, candidates, label="кандидаты", alpha=0.5)
    axis.bar(labels, alerts, label="оповещения")
    axis.set_title("Backtest: кандидаты и отправленные оповещения")
    axis.tick_params(axis="x", rotation=45)
    axis.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "backtest_summary.png")
    plt.close(fig)

    delays = [item.median_delay_h for item in summaries if item.median_delay_h is not None]
    if delays:
        fig, axis = plt.subplots(figsize=(7, 4))
        axis.hist(delays, bins=10)
        axis.set_xlabel("Медианная задержка, ч")
        axis.set_ylabel("Места")
        fig.tight_layout()
        fig.savefig(output_dir / "delay_distribution.png")
        plt.close(fig)


def load_summaries(path: Path) -> list[BacktestSummary]:
    """Прочитать backtest_summary.csv для команды /stats."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)

        def optional_int(value: str | None) -> int | None:
            return int(value) if value else None

        def optional_float(value: str | None) -> float | None:
            return float(value) if value else None

        result: list[BacktestSummary] = []
        for row in reader:
            result.append(
                BacktestSummary(
                    scope=row.get("scope", ""),
                    place=row.get("place", ""),
                    candidates=int(row.get("candidates") or 0),
                    alerts=int(row.get("alerts") or 0),
                    suppressed_night=int(row.get("suppressed_night") or 0),
                    suppressed_industrial=int(row.get("suppressed_industrial") or 0),
                    suppressed_wind=int(row.get("suppressed_wind") or 0),
                    suppressed_no_weather=int(row.get("suppressed_no_weather") or 0),
                    false_alarms=optional_int(row.get("false_alarms")),
                    misses=optional_int(row.get("misses")),
                    median_delay_h=optional_float(row.get("median_delay_h")),
                    time_error_h=optional_float(row.get("time_error_h")),
                    note=row.get("note", ""),
                )
            )
        return result
