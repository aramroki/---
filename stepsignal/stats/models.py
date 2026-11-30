# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Модели результатов backtest и табеля точности."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BacktestRow:
    """Одна проверенная пара «пожар — место»."""

    scope: str  # "pilot" или "country"
    place: str
    cluster_id: str
    acquired_utc: str
    decision: str  # alert / suppressed_* / no_weather
    distance_km: float
    predicted_min_h: float | None
    predicted_max_h: float | None
    observed_h: float | None
    delay_h: float | None

    def as_csv_row(self) -> list[str | float | None]:
        """Представление для CSV."""
        return [
            self.scope,
            self.place,
            self.cluster_id,
            self.acquired_utc,
            self.decision,
            round(self.distance_km, 2),
            self.predicted_min_h,
            self.predicted_max_h,
            self.observed_h,
            self.delay_h,
        ]


@dataclass(frozen=True)
class BacktestSummary:
    """Итоговая строка табеля точности для одного места/охвата."""

    scope: str
    place: str
    candidates: int
    alerts: int
    suppressed_night: int
    suppressed_industrial: int
    suppressed_wind: int
    suppressed_no_weather: int
    false_alarms: int | None
    misses: int | None
    median_delay_h: float | None
    time_error_h: float | None
    note: str

    def as_csv_row(self) -> list[str | int | float | None]:
        """Представление для CSV; пустые значения остаются пустыми."""
        return [
            self.scope,
            self.place,
            self.candidates,
            self.alerts,
            self.suppressed_night,
            self.suppressed_industrial,
            self.suppressed_wind,
            self.suppressed_no_weather,
            "" if self.false_alarms is None else self.false_alarms,
            "" if self.misses is None else self.misses,
            "" if self.median_delay_h is None else round(self.median_delay_h, 2),
            "" if self.time_error_h is None else round(self.time_error_h, 2),
            self.note,
        ]
