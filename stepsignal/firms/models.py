# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Модели данных FIRMS: одна точка пожара и кластер соседних точек."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class FirePoint:
    """Одна детекция VIIRS (один пиксель)."""

    lat: float
    lon: float
    acq_date: str  # YYYY-MM-DD, UTC
    acq_time: str  # HHMM, UTC (может быть без ведущего нуля в CSV)
    satellite: str
    confidence: str
    bright_ti4: float | None = None
    bright_ti5: float | None = None
    frp: float | None = None
    daynight: str | None = None
    source: str = ""
    hotspot_type: int | None = None

    @property
    def acquired_utc(self) -> datetime:
        """Время засечки спутником в UTC (для подписи в оповещении)."""
        hour = int(self.acq_time[:2])
        minute = int(self.acq_time[2:4])
        date = datetime.strptime(self.acq_date, "%Y-%m-%d").replace(tzinfo=UTC)
        return date.replace(hour=hour, minute=minute)

    @property
    def dedupe_key(self) -> tuple[float, float, str, str, str]:
        """Ключ для устранения повторов между источниками и тайлами."""
        return (
            round(self.lat, 5),
            round(self.lon, 5),
            self.acq_date,
            self.acq_time,
            self.satellite,
        )


@dataclass(frozen=True)
class FireCluster:
    """Группа соседних точек, которую мы считаем одним пожаром."""

    cluster_id: str
    lat: float
    lon: float
    points: tuple[FirePoint, ...]
    acquired_utc: datetime
    max_frp: float | None
    source: str

    @property
    def size(self) -> int:
        """Число пикселей в кластере."""
        return len(self.points)

    @property
    def satellites(self) -> tuple[str, ...]:
        """Спутники, детектировавшие кластер."""
        return tuple(sorted({point.satellite for point in self.points}))
