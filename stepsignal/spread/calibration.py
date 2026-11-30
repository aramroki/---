# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Калибровка коэффициентов распространения по размеченным случаям архива.

Входной CSV должен содержать реально измеренные случаи:
distance_km,wind_kmh,humidity_pct,fuel_type,observed_hours
Без таких данных калибровка не выполняется и результаты не выдумываются.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path

from stepsignal.spread.model import TimeRange, estimate_time_range
from stepsignal.spread.params import BASE_SPEED_KMH, SpreadParams

LOG = logging.getLogger(__name__)
REQUIRED_COLUMNS = (
    "distance_km",
    "wind_kmh",
    "humidity_pct",
    "fuel_type",
    "observed_hours",
)


@dataclass(frozen=True)
class CalibrationCase:
    """Один размеченный случай: расстояние, погода и наблюдаемое время."""

    distance_km: float
    wind_kmh: float
    humidity_pct: float
    fuel_type: str
    observed_hours: float


def load_cases(path: Path) -> list[CalibrationCase]:
    """Прочитать CSV; битые строки пропустить."""
    if not path.exists():
        raise FileNotFoundError(f"Нет файла калибровки: {path}")
    text = path.read_text(encoding="utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames is None or not set(REQUIRED_COLUMNS).issubset(reader.fieldnames):
        raise ValueError(
            "Нужны колонки: " + ",".join(REQUIRED_COLUMNS)
        )

    cases: list[CalibrationCase] = []
    for row in reader:
        try:
            case = CalibrationCase(
                distance_km=float(row["distance_km"]),
                wind_kmh=float(row["wind_kmh"]),
                humidity_pct=float(row["humidity_pct"]),
                fuel_type=str(row["fuel_type"]).strip(),
                observed_hours=float(row["observed_hours"]),
            )
        except (TypeError, ValueError):
            LOG.warning("Пропущена битая строка калибровки")
            continue
        if case.distance_km > 0 and case.observed_hours > 0:
            cases.append(case)
    return cases


def _midpoint(time_range: TimeRange) -> float:
    """Середина диапазона времени."""
    return (time_range.min_hours + time_range.max_hours) / 2.0


def _mean_relative_error(cases: list[CalibrationCase], params: SpreadParams) -> float:
    """Средняя относительная ошибка середины диапазона."""
    errors: list[float] = []
    for case in cases:
        predicted = _midpoint(
            estimate_time_range(
                case.distance_km,
                case.wind_kmh,
                case.humidity_pct,
                case.fuel_type,
                params,
            )
        )
        errors.append(abs(predicted - case.observed_hours) / case.observed_hours)
    return sum(errors) / len(errors)


def fit_params(cases: list[CalibrationCase]) -> tuple[SpreadParams, float]:
    """Простой перебор коэффициентов по минимальной относительной ошибке."""
    if not cases:
        raise ValueError("Нет данных для калибровки")

    best_params = SpreadParams()
    best_error = _mean_relative_error(cases, best_params)
    base = SpreadParams()
    for scale_index in range(11):
        scale = 0.5 + scale_index * 0.1
        base_speeds = {
            fuel: round(speed * scale, 4) for fuel, speed in BASE_SPEED_KMH.items()
        }
        for wind_index in range(31):
            wind_coeff = round(wind_index * 0.01, 3)
            for humidity_index in range(21):
                humidity_coeff = round(humidity_index * 0.05, 3)
                candidate = SpreadParams(
                    base_speed_kmh=base_speeds,
                    wind_coeff=wind_coeff,
                    humidity_coeff=humidity_coeff,
                    uncertainty=base.uncertainty,
                )
                error = _mean_relative_error(cases, candidate)
                if error < best_error:
                    best_error = error
                    best_params = candidate
    return best_params, best_error


def run_calibration(input_csv: Path, output_json: Path) -> dict[str, object]:
    """Подобрать параметры и записать отчёт с честными метаданными."""
    cases = load_cases(input_csv)
    params, error = fit_params(cases)
    report: dict[str, object] = {
        "calibrated": True,
        "cases": len(cases),
        "mean_relative_error": round(error, 4),
        "params": params.to_dict(),
        "warning": (
            "Коэффициенты подобраны по предоставленным случаям. "
            "Это не научно подтверждённые значения; нужна независимая проверка."
        ),
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
