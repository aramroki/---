# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Настройки проекта из переменных окружения и .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    """Все настройки, необходимые для запуска бота."""

    bot_token: str
    database_url: str
    settlements_db: Path
    stats_summary_path: Path = PROJECT_ROOT / "data" / "results" / "backtest_summary.csv"
    firms_map_key: str = ""
    firms_sources: tuple[str, ...] = (
        "VIIRS_SNPP_NRT",
        "VIIRS_NOAA20_NRT",
        "VIIRS_NOAA21_NRT",
    )
    firms_buffer_km: int = 120
    firms_day_range: int = 1
    poll_minutes: int = 20
    cluster_radius_km: float = 5.0
    weather_cache_minutes: float = 45.0
    weather_grid_deg: float = 0.2
    wind_tolerance_deg: float = 45.0
    fuel_type: str = "steppe"
    spread_uncertainty: float = 0.5
    local_timezone: str = "Asia/Almaty"
    night_start_hour: int = 22
    night_end_hour: int = 7
    serious_frp_mw: float = 20.0
    serious_wind_kmh: float = 15.0
    serious_distance_km: float = 10.0
    dedupe_hours: int = 6
    telegram_max_per_second: float = 30.0
    max_subscriptions: int = 5
    default_radius_km: int = 25
    min_radius_km: int = 10
    max_radius_km: int = 50
    log_level: str = "INFO"
    log_file: str = ""
    miniapp_url: str = "https://stepsignal-aramroki.fly.dev/"

    @classmethod
    def from_env(cls, *, require_bot_token: bool = True) -> Settings:
        """Прочитать .env; токен обязателен только для запуска бота."""
        load_dotenv(PROJECT_ROOT / ".env")
        token = os.getenv("BOT_TOKEN", "").strip()
        if require_bot_token and (not token or "PLACEHOLDER" in token):
            raise ValueError("Укажите реальный BOT_TOKEN в файле .env")
        if not token:
            token = "not-used-in-scripts"

        database_url = os.getenv("DATABASE_URL", "").strip()
        if not database_url:
            database_path = PROJECT_ROOT / "data" / "stepsignal.sqlite"
            database_path.parent.mkdir(parents=True, exist_ok=True)
            database_url = f"sqlite:///{database_path.as_posix()}"

        settlements_db = PROJECT_ROOT / "data" / "settlements.sqlite"
        return cls(
            bot_token=token,
            database_url=database_url,
            settlements_db=settlements_db,
            firms_map_key=os.getenv("FIRMS_MAP_KEY", "").strip(),
            firms_sources=tuple(
                source.strip()
                for source in os.getenv(
                    "FIRMS_SOURCES", "VIIRS_SNPP_NRT,VIIRS_NOAA20_NRT,VIIRS_NOAA21_NRT"
                ).split(",")
                if source.strip()
            ),
            firms_buffer_km=int(os.getenv("FIRMS_BUFFER_KM", "120")),
            firms_day_range=int(os.getenv("FIRMS_DAY_RANGE", "1")),
            poll_minutes=int(os.getenv("POLL_MINUTES", "20")),
            cluster_radius_km=float(os.getenv("CLUSTER_RADIUS_KM", "5")),
            weather_cache_minutes=float(os.getenv("WEATHER_CACHE_MINUTES", "45")),
            weather_grid_deg=float(os.getenv("WEATHER_GRID_DEG", "0.2")),
            wind_tolerance_deg=float(os.getenv("WIND_TOLERANCE_DEG", "45")),
            fuel_type=os.getenv("FUEL_TYPE", "steppe"),
            spread_uncertainty=float(os.getenv("SPREAD_UNCERTAINTY", "0.5")),
            local_timezone=os.getenv("LOCAL_TIMEZONE", "Asia/Almaty"),
            night_start_hour=int(os.getenv("NIGHT_START_HOUR", "22")),
            night_end_hour=int(os.getenv("NIGHT_END_HOUR", "7")),
            serious_frp_mw=float(os.getenv("SERIOUS_FRP_MW", "20")),
            serious_wind_kmh=float(os.getenv("SERIOUS_WIND_KMH", "15")),
            serious_distance_km=float(os.getenv("SERIOUS_DISTANCE_KM", "10")),
            dedupe_hours=int(os.getenv("DEDUPE_HOURS", "6")),
            telegram_max_per_second=float(os.getenv("TELEGRAM_MAX_PER_SECOND", "30")),
            max_subscriptions=int(os.getenv("MAX_SUBSCRIPTIONS", "5")),
            default_radius_km=int(os.getenv("DEFAULT_RADIUS_KM", "25")),
            min_radius_km=int(os.getenv("MIN_RADIUS_KM", "10")),
            max_radius_km=int(os.getenv("MAX_RADIUS_KM", "50")),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            log_file=os.getenv("LOG_FILE", "").strip(),
            miniapp_url=os.getenv(
                "MINIAPP_URL", "https://stepsignal-aramroki.fly.dev/"
            ).strip(),
        )
