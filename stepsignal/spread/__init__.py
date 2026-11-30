# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Оценка времени до места диапазоном и калибровка параметров."""

from stepsignal.spread.model import TimeRange, estimate_speed_kmh, estimate_time_range
from stepsignal.spread.params import SpreadParams

__all__ = ["SpreadParams", "TimeRange", "estimate_speed_kmh", "estimate_time_range"]
