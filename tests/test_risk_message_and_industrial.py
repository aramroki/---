# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты текста оповещения и конфига промышленных источников."""

from pathlib import Path

from stepsignal.firms.models import FireCluster, FirePoint
from stepsignal.i18n import Translator
from stepsignal.risk.engine import RiskDecision
from stepsignal.risk.industrial import is_industrial, load_industrial
from stepsignal.risk.message import direction_key, format_alert
from stepsignal.storage import SubscriptionView
from stepsignal.weather.models import WeatherSnapshot


def _cluster(frp: float = 25.0) -> FireCluster:
    point = FirePoint(
        lat=50.0,
        lon=80.0,
        acq_date="2026-06-15",
        acq_time="0945",
        satellite="N20",
        confidence="nominal",
        frp=frp,
    )
    return FireCluster(
        cluster_id="test-id",
        lat=50.0,
        lon=80.0,
        points=(point,),
        acquired_utc=point.acquired_utc,
        max_frp=frp,
        source="test",
    )


def _weather() -> WeatherSnapshot:
    return WeatherSnapshot.now(
        lat=50.0,
        lon=80.0,
        wind_speed_kmh=20,
        wind_direction_from_deg=0,
        relative_humidity_pct=40,
    )


def test_alert_contains_timestamp_side_and_disclaimer() -> None:
    """В сообщении есть время спутника, сторона света и пометка про 112."""
    decision = RiskDecision(True, "ok", 5.5, 180.0, False, False)
    text = format_alert(
        _cluster(),
        decision,
        _weather(),
        SubscriptionView(1, "Село", 49.95, 80.0, 25),
        Translator.load_all()["ru"],
    )
    assert "2026-06-15 09:45 UTC" in text
    assert "юг" in text
    assert "Это не замена 112. При опасности звоните 112." in text
    assert "Радиус подписки: 25 км" in text


def test_alert_shows_time_range() -> None:
    """Диапазон времени выводится отдельной строкой."""
    from stepsignal.spread.model import TimeRange

    decision = RiskDecision(True, "ok", 5.5, 180.0, False, False)
    text = format_alert(
        _cluster(),
        decision,
        _weather(),
        SubscriptionView(1, "Село", 49.95, 80.0, 25),
        Translator.load_all()["ru"],
        eta=TimeRange(2.2, 4.6),
    )
    assert "2–5 ч" in text
    assert "требует калибровки" in text


def test_kazakh_alert_has_disclaimer() -> None:
    """Казахское сообщение тоже содержит пометку про 112."""
    decision = RiskDecision(True, "ok", 5.5, 180.0, False, False)
    text = format_alert(
        _cluster(),
        decision,
        _weather(),
        SubscriptionView(1, "Ауыл", 49.95, 80.0, 25),
        Translator.load_all()["kk"],
    )
    assert "112" in text
    assert "Ауыл" in text


def test_direction_names() -> None:
    """Восемь сторон света по азимуту."""
    assert direction_key(0) == "dir_n"
    assert direction_key(90) == "dir_e"
    assert direction_key(180) == "dir_s"
    assert direction_key(270) == "dir_w"
    assert direction_key(359) == "dir_n"


def test_industrial_yaml(tmp_path: Path) -> None:
    """Пустой список и одна проверенная координата."""
    empty = tmp_path / "empty.yaml"
    empty.write_text("industrial_sources: []\n", encoding="utf-8")
    assert load_industrial(empty) == []

    configured = tmp_path / "industrial.yaml"
    configured.write_text(
        "industrial_sources:\n"
        "  - lat: 50.0\n"
        "    lon: 80.0\n"
        "    radius_km: 5\n"
        "    description: тестовый источник\n",
        encoding="utf-8",
    )
    sources = load_industrial(configured)
    assert len(sources) == 1
    assert is_industrial(_cluster(), sources) is True
    assert is_industrial(_cluster(), []) is False


def test_archive_hotspot_type_two_is_industrial() -> None:
    """В архиве тип 2 — стационарный источник, его тоже отсекаем."""
    point = FirePoint(
        lat=50.0,
        lon=80.0,
        acq_date="2026-06-15",
        acq_time="0945",
        satellite="N20",
        confidence="nominal",
        hotspot_type=2,
    )
    cluster = FireCluster(
        "x", 50.0, 80.0, (point,), point.acquired_utc, 25.0, "archive"
    )
    assert is_industrial(cluster, []) is True
