# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Настраиваемая таблица параметров скорости распространения огня (диапазон).

ВСЕ числа здесь — ПРИМЕРНЫЕ и ТРЕБУЮТ КАЛИБРОВКИ по архиву пожаров.
Они не являются научно подтверждёнными и не должны выдаваться за таковые.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from stepsignal.config import Settings

FUEL_TYPES = ("steppe", "shrub", "forest", "agriculture", "unknown")

# Примерные базовые скорости при штиле и влажности 30%, км/ч. ТРЕБУЮТ КАЛИБРОВКИ.
BASE_SPEED_KMH: dict[str, float] = {
    "steppe": 0.8,
    "shrub": 0.5,
    "forest": 0.3,
    "agriculture": 0.6,
    "unknown": 0.5,
}


def _clamp(value: float, low: float, high: float) -> float:
    """Ограничить значение диапазоном."""
    return max(low, min(high, value))


@dataclass(frozen=True)
class SpreadParams:
    """Коэффициенты модели (примерные, подлежат калибровке)."""

    base_speed_kmh: Mapping[str, float] = field(
        default_factory=lambda: dict(BASE_SPEED_KMH)
    )
    wind_coeff: float = 0.15
    humidity_coeff: float = 0.5
    humidity_reference_pct: float = 30.0
    uncertainty: float = 0.5
    min_speed_kmh: float = 0.05
    max_speed_kmh: float = 30.0

    @classmethod
    def from_settings(cls, settings: Settings) -> SpreadParams:
        """Собрать параметры из настроек проекта."""
        return cls(uncertainty=settings.spread_uncertainty)

    def to_dict(self) -> dict[str, object]:
        """Сериализация для отчёта калибровки."""
        return {
            "base_speed_kmh": dict(self.base_speed_kmh),
            "wind_coeff": self.wind_coeff,
            "humidity_coeff": self.humidity_coeff,
            "humidity_reference_pct": self.humidity_reference_pct,
            "uncertainty": self.uncertainty,
            "min_speed_kmh": self.min_speed_kmh,
            "max_speed_kmh": self.max_speed_kmh,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> SpreadParams:
        """Загрузить параметры из JSON калибровки."""
        base = data.get("base_speed_kmh")
        return cls(
            base_speed_kmh=dict(base) if isinstance(base, dict) else dict(BASE_SPEED_KMH),
            wind_coeff=float(data.get("wind_coeff", 0.15)),
            humidity_coeff=float(data.get("humidity_coeff", 0.5)),
            humidity_reference_pct=float(data.get("humidity_reference_pct", 30.0)),
            uncertainty=float(data.get("uncertainty", 0.5)),
            min_speed_kmh=float(data.get("min_speed_kmh", 0.05)),
            max_speed_kmh=float(data.get("max_speed_kmh", 30.0)),
        )
