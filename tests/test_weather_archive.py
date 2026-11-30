# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты исторической погоды Open-Meteo (фиктивный HTTP-transport)."""

from datetime import UTC, datetime

import httpx

from stepsignal.weather.archive import WeatherArchiveClient

PAYLOAD = {
    "hourly": {
        "time": ["2026-06-15T08:00", "2026-06-15T09:00", "2026-06-15T10:00"],
        "wind_speed_10m": [10, 20, 30],
        "wind_direction_10m": [0, 90, 180],
        "relative_humidity_2m": [50, 40, 30],
    }
}


def test_archive_picks_nearest_hour_and_caches() -> None:
    """09:45 UTC → час засечки 09:00; повтор берётся из кэша."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=PAYLOAD)

    client = WeatherArchiveClient()
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    acquired = datetime(2026, 6, 15, 9, 45, tzinfo=UTC)

    with client:
        first = client.get(50.0, 80.0, acquired)
        second = client.get(50.1, 80.1, acquired)

    assert len(requests) == 1
    assert first is not None and second is not None
    assert first.wind_speed_kmh == 20
    assert first.wind_direction_from_deg == 90
    assert first.relative_humidity_pct == 40
    assert first.observed_at == "2026-06-15T09:00"


def test_error_response_returns_none() -> None:
    """Ошибка Archive API не роняет backtest."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": True, "reason": "bad"})

    client = WeatherArchiveClient()
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    with client:
        assert client.get(50.0, 80.0, datetime(2026, 6, 15, tzinfo=UTC)) is None
