# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты Open-Meteo на фиктивном HTTP-transport (без сети)."""

from datetime import UTC, datetime, timedelta

import httpx

from stepsignal.weather import WeatherClient

CENTERS = [(49.80, 73.20), (49.82, 73.22), (50.50, 73.60)]
PAYLOAD = [
    {
        "current": {
            "time": "2026-11-29T12:00",
            "wind_speed_10m": 18.5,
            "wind_direction_10m": 270,
            "relative_humidity_2m": 35,
        }
    },
    {
        "current": {
            "time": "2026-11-29T12:00",
            "wind_speed_10m": 9.0,
            "wind_direction_10m": 315,
            "relative_humidity_2m": 60,
        }
    },
]


def test_batching_and_cache() -> None:
    """Три центра объединяются в один запрос, повтор берётся из кэша."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=PAYLOAD)

    client = WeatherClient(cache_minutes=45, grid_deg=0.2)
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))

    with client:
        first = client.get_many(CENTERS)
        second = client.get_many(CENTERS)

    assert len(requests) == 1  # две близкие точки в одной ячейке сетки
    assert set(first) == set(CENTERS)
    assert first == second
    assert first[(49.80, 73.20)].wind_direction_from_deg == 270
    assert first[(49.80, 73.20)].wind_direction_to_deg == 90
    assert first[(49.80, 73.20)].relative_humidity_pct == 35
    assert first[(50.50, 73.60)].wind_direction_from_deg == 315


def test_cache_expiry() -> None:
    """При TTL=0 второй вызов снова идёт в API."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=PAYLOAD[:1])

    client = WeatherClient(cache_minutes=45, grid_deg=0.2)
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    with client:
        client.get_many(CENTERS[:1])
        key = client._group_key(*CENTERS[0])
        _, snapshot = client._cache[key]
        client._cache[key] = (datetime.now(UTC) - timedelta(minutes=60), snapshot)
        client.get_many(CENTERS[:1])
    assert len(requests) == 2


def test_error_response_does_not_raise() -> None:
    """Ошибка Open-Meteo и битой JSON не роняют опрос."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": True, "reason": "bad variable"})

    client = WeatherClient(cache_minutes=45)
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    with client:
        assert client.get(49.8, 73.2) is None


def test_retry_after() -> None:
    """429 с retry-after: 0 превращается в успешный ответ без долгой паузы."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"retry-after": "0"})
        return httpx.Response(200, json=[PAYLOAD[0]])

    client = WeatherClient(cache_minutes=45)
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    with client:
        snapshot = client.get(49.8, 73.2)
    assert snapshot is not None
    assert calls == 2
