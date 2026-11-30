# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты калибровки коэффициентов по размеченным случаям."""

import json
from pathlib import Path

import pytest

from stepsignal.spread.calibration import (
    CalibrationCase,
    fit_params,
    load_cases,
    run_calibration,
)
from stepsignal.spread.model import estimate_time_range
from stepsignal.spread.params import BASE_SPEED_KMH, SpreadParams


def _observed(distance: float, wind: float, humidity: float, params: SpreadParams) -> float:
    """Середина диапазона — наблюдаемое время в синтетическом тесте."""
    result = estimate_time_range(distance, wind, humidity, "steppe", params)
    return (result.min_hours + result.max_hours) / 2


def test_fit_recovers_synthetic_params() -> None:
    """По синтетическим случаям перебор находит близкие коэффициенты."""
    truth = SpreadParams(
        base_speed_kmh=dict(BASE_SPEED_KMH),
        wind_coeff=0.12,
        humidity_coeff=0.4,
        uncertainty=0.5,
    )
    cases = [
        CalibrationCase(10.0, wind, humidity, "steppe", _observed(10.0, wind, humidity, truth))
        for wind, humidity in ((0.0, 30.0), (10.0, 30.0), (20.0, 60.0), (30.0, 80.0))
    ]
    fitted, error = fit_params(cases)
    assert error < 0.02
    assert abs(fitted.wind_coeff - 0.12) < 0.02
    assert abs(fitted.humidity_coeff - 0.4) < 0.06


def test_run_calibration_writes_honest_report(tmp_path: Path) -> None:
    """Отчёт содержит предупреждение, что значения не подтверждены."""
    params = SpreadParams()
    csv_path = tmp_path / "cases.csv"
    csv_path.write_text(
        "distance_km,wind_kmh,humidity_pct,fuel_type,observed_hours\n"
        f"10,10,30,steppe,{_observed(10, 10, 30, params)}\n"
        f"20,20,50,steppe,{_observed(20, 20, 50, params)}\n",
        encoding="utf-8",
    )
    output = tmp_path / "params.json"
    report = run_calibration(csv_path, output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert report["cases"] == 2
    assert saved["calibrated"] is True
    assert "не научно подтверждён" in saved["warning"]


def test_missing_input_raises(tmp_path: Path) -> None:
    """Без файла данных калибровка не выдумывает результаты."""
    with pytest.raises(FileNotFoundError):
        load_cases(tmp_path / "нет.csv")


def test_broken_rows_are_skipped(tmp_path: Path) -> None:
    """Битые строки не ломают калибровку."""
    path = tmp_path / "cases.csv"
    path.write_text(
        "distance_km,wind_kmh,humidity_pct,fuel_type,observed_hours\n"
        "10,10,30,steppe,2.0\n"
        "ошибка,10,30,steppe,2.0\n",
        encoding="utf-8",
    )
    assert len(load_cases(path)) == 1
