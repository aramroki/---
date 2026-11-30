# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Построение базы населённых пунктов Казахстана из OpenStreetMap и GeoNames.

Источники (только реальные данные, координаты не придумываются):
- OpenStreetMap через Overpass API: place=city|town|village|hamlet;
- GeoNames (KZ.zip, admin1CodesASCII.txt, admin2Codes.txt): пропущенные названия,
  область/район и пункты, которых нет в OSM.

Правила заполнения языковых тегов описаны в ``parse_alternate_names``.
"""

from __future__ import annotations

import io
import json
import logging
import math
import re
import sqlite3
import time
import unicodedata
import zipfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path

import httpx

LOG = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OVERPASS_ENDPOINTS: tuple[str, ...] = (
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.osm.ch/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
GEONAMES_BASE = "https://download.geonames.org/export/dump"

PLACE_TAGS = frozenset({"city", "town", "village", "hamlet"})
GEONAMES_POPULATED_CODES = frozenset(
    {"PPLC", "PPLA", "PPLA2", "PPLA3", "PPLA4", "PPL", "PPLL"}
)
FEATURE_TO_PLACE = {
    "PPLC": "city",
    "PPLA": "city",
    "PPLA2": "town",
    "PPLA3": "town",
    "PPLA4": "town",
    "PPL": "village",
    "PPLL": "hamlet",
}

# Только проверка «не вылезло ли за пределы страны», не источник координат.
KZ_BBOX = (40.0, 46.0, 56.0, 88.0)  # min_lat, min_lon, max_lat, max_lon
MATCH_RADIUS_KM = 15.0
GRID_SIZE_DEG = 0.25

OVERPASS_QUERY = """[out:json][timeout:180];
area["ISO3166-1"="KZ"]->.kz;
(
  node["place"~"^(city|town|village|hamlet)$"](area.kz);
  way["place"~"^(city|town|village|hamlet)$"](area.kz);
  relation["place"~"^(city|town|village|hamlet)$"](area.kz);
);
out center tags;
"""

RU_PREFIX = re.compile(r"^ru:(.+)$", re.IGNORECASE)
KK_PREFIX = re.compile(r"^kk:(.+)$", re.IGNORECASE)
CYRILLIC = re.compile(r"[\u0400-\u04FF]")
DIGITS = re.compile(r"\d+")


@dataclass
class Settlement:
    """Одна запись о населённом пункте."""

    source: str  # "osm" или "geonames"
    source_id: str  # "node/123" или "geonames/456"
    name: str
    lat: float
    lon: float
    place: str
    name_ru: str | None = None
    name_kk: str | None = None
    region: str | None = None
    district: str | None = None
    population: int | None = None
    osm_id: str | None = None
    geonames_id: str | None = None


@dataclass(frozen=True)
class GeoNamesPlace:
    """Пункт из выгрузки GeoNames."""

    geonameid: str
    name: str
    lat: float
    lon: float
    place: str
    region: str | None
    district: str | None
    population: int | None
    name_ru: str | None
    name_kk: str | None
    names: tuple[str, ...]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Расстояние между точками по формуле гаверсинуса, км.

    В шаге 5 появится общая версия в stepsignal.geo; здесь локальная копия
    нужна только для сопоставления OSM и GeoNames.
    """
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(min(1.0, a)))


def in_kz_bbox(lat: float, lon: float) -> bool:
    """Грубая проверка, что координаты не вне района Казахстана."""
    min_lat, min_lon, max_lat, max_lon = KZ_BBOX
    return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon


def _to_int(value: object) -> int | None:
    """Безопасно достать целое число из тега или строки GeoNames."""
    if value is None or value == "":
        return None
    numbers = DIGITS.findall(str(value).replace("\u00a0", ""))
    return int("".join(numbers)) if numbers else None


def normalize_name(name: str) -> str:
    """Привести название к сопоставимому виду (ё → е, без пунктуации)."""
    text = unicodedata.normalize("NFKD", name).lower().replace("ё", "е")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^\w\s-]", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def parse_alternate_names(raw: str) -> tuple[str | None, str | None, tuple[str, ...]]:
    """Достать русское и казахское название из alternatenames GeoNames.

    Приоритет: явные префиксы ``ru:`` и ``kk:``. Если явного ``ru:`` нет,
    а кириллический вариант ровно один, он используется как русское название
    (это эвристика, описанная в METHODOLOGY.md). Казахское название без
    явного ``kk:`` не угадывается — поле остаётся пустым.
    """
    ru_explicit: list[str] = []
    kk_explicit: list[str] = []
    all_names: list[str] = []
    cyrillic: list[str] = []

    for token in raw.split(","):
        token = token.strip()
        if not token:
            continue
        if match := RU_PREFIX.match(token):
            ru_explicit.append(match.group(1).strip())
        elif match := KK_PREFIX.match(token):
            kk_explicit.append(match.group(1).strip())
        else:
            all_names.append(token)
            if CYRILLIC.search(token):
                cyrillic.append(token)

    unique_cyrillic = list(dict.fromkeys(cyrillic))
    ru = (
        ru_explicit[0]
        if ru_explicit
        else (unique_cyrillic[0] if len(unique_cyrillic) == 1 else None)
    )
    kk = kk_explicit[0] if kk_explicit else None
    return ru or None, kk or None, tuple(all_names)


def parse_admin_codes(text: str) -> dict[str, str]:
    """Разобрать admin1CodesASCII.txt / admin2Codes.txt: код → название."""
    result: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip():
            result[parts[0].strip()] = parts[1].strip()
    return result


def parse_osm_elements(payload: Mapping[str, object]) -> list[Settlement]:
    """Разобрать ответ Overpass в список населённых пунктов."""
    result: list[Settlement] = []
    elements = payload.get("elements", [])
    if not isinstance(elements, list):
        raise ValueError("Ответ Overpass не содержит списка elements")

    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if not isinstance(tags, dict):
            continue
        place = str(tags.get("place", ""))
        if place not in PLACE_TAGS:
            continue

        name = str(tags.get("name") or tags.get("name:ru") or tags.get("name:kk") or "").strip()
        if not name:
            continue

        center = element.get("center") or {}
        raw_lat = element.get("lat", center.get("lat") if isinstance(center, dict) else None)
        raw_lon = element.get("lon", center.get("lon") if isinstance(center, dict) else None)
        if raw_lat is None or raw_lon is None:
            continue
        lat, lon = float(raw_lat), float(raw_lon)
        if not in_kz_bbox(lat, lon):
            continue

        object_type = str(element.get("type", "node"))
        object_id = str(element.get("id", ""))
        source_id = f"{object_type}/{object_id}"
        result.append(
            Settlement(
                source="osm",
                source_id=source_id,
                name=name,
                lat=lat,
                lon=lon,
                place=place,
                name_ru=str(tags["name:ru"]) if tags.get("name:ru") else None,
                name_kk=str(tags["name:kk"]) if tags.get("name:kk") else None,
                population=_to_int(tags.get("population")),
                osm_id=source_id,
            )
        )
    return result


def parse_geonames_row(
    line: str,
    admin1: Mapping[str, str],
    admin2: Mapping[str, str],
) -> GeoNamesPlace | None:
    """Разобрать одну строку KZ.txt; вернуть None для неподходящих записей."""
    parts = line.rstrip("\n").split("\t")
    if len(parts) < 15:
        return None
    if parts[6] != "P" or parts[7] not in GEONAMES_POPULATED_CODES:
        return None
    if parts[8] != "KZ":
        return None
    try:
        lat, lon = float(parts[4]), float(parts[5])
    except ValueError:
        return None
    if not in_kz_bbox(lat, lon):
        return None

    name = parts[1].strip()
    if not name:
        return None
    ru, kk, alternates = parse_alternate_names(parts[3])
    code1, code2 = parts[10].strip(), parts[11].strip()
    key1 = f"KZ.{code1}" if code1 else ""
    key2 = f"KZ.{code1}.{code2}" if code1 and code2 else ""

    return GeoNamesPlace(
        geonameid=parts[0].strip(),
        name=name,
        lat=lat,
        lon=lon,
        place=FEATURE_TO_PLACE[parts[7]],
        region=admin1.get(key1),
        district=admin2.get(key2),
        population=_to_int(parts[14]),
        name_ru=ru,
        name_kk=kk,
        names=tuple(dict.fromkeys((name, *alternates))),
    )


class _Grid:
    """Простая решётка для быстрого поиска соседей по координатам."""

    def __init__(self, items: Sequence[object], size: float = GRID_SIZE_DEG) -> None:
        self.size = size
        self.cells: dict[tuple[int, int], list[object]] = {}
        for item in items:
            lat = getattr(item, "lat")
            lon = getattr(item, "lon")
            self.cells.setdefault(self._key(lat, lon), []).append(item)

    def _key(self, lat: float, lon: float) -> tuple[int, int]:
        return math.floor(lat / self.size), math.floor(lon / self.size)

    def candidates(self, lat: float, lon: float) -> Iterator[object]:
        """Вернуть объекты из центральной и восьми соседних ячеек."""
        cell_lat, cell_lon = self._key(lat, lon)
        for d_lat in (-1, 0, 1):
            for d_lon in (-1, 0, 1):
                yield from self.cells.get((cell_lat + d_lat, cell_lon + d_lon), ())


def _name_score(left: str, names: Iterable[str]) -> float:
    """Максимальное сходство названия с любым вариантом из GeoNames."""
    target = normalize_name(left)
    best = 0.0
    for candidate in names:
        score = SequenceMatcher(None, target, normalize_name(candidate)).ratio()
        best = max(best, score)
    return best


def enrich_from_geonames(
    settlements: list[Settlement], geo_places: Sequence[GeoNamesPlace]
) -> set[str]:
    """Заполнить пропущенные поля OSM данными GeoNames.

    Возвращает множество geonameid, которые уже использованы (чтобы не
    добавлять их второй раз как отдельные пункты).
    """
    grid = _Grid(geo_places)
    used: set[str] = set()

    for settlement in settlements:
        best: tuple[float, float, GeoNamesPlace] | None = None
        for candidate_obj in grid.candidates(settlement.lat, settlement.lon):
            candidate = candidate_obj
            if not isinstance(candidate, GeoNamesPlace):
                continue
            distance = haversine_km(
                settlement.lat, settlement.lon, candidate.lat, candidate.lon
            )
            if distance > MATCH_RADIUS_KM:
                continue
            aliases = tuple(
                filter(None, (settlement.name, settlement.name_ru, settlement.name_kk))
            )
            score = max(_name_score(alias, candidate.names) for alias in aliases)
            if distance > 3.0 and score < 0.6:
                continue
            rank = (distance, -score)
            if best is None or rank < (best[0], best[1]):
                best = (distance, score, candidate)

        if best is None:
            continue
        candidate = best[2]
        settlement.name_ru = settlement.name_ru or candidate.name_ru
        settlement.name_kk = settlement.name_kk or candidate.name_kk
        settlement.region = settlement.region or candidate.region
        settlement.district = settlement.district or candidate.district
        settlement.population = settlement.population or candidate.population
        settlement.geonames_id = candidate.geonameid
        used.add(candidate.geonameid)

    return used


def add_geonames_only(
    settlements: list[Settlement],
    geo_places: Sequence[GeoNamesPlace],
    used_ids: set[str],
) -> None:
    """Добавить пункты, которые есть в GeoNames, но отсутствуют в OSM."""
    osm_grid = _Grid(settlements)
    for geo in geo_places:
        if geo.geonameid in used_ids:
            continue
        duplicate = False
        for existing_obj in osm_grid.candidates(geo.lat, geo.lon):
            existing = existing_obj
            if not isinstance(existing, Settlement):
                continue
            distance = haversine_km(geo.lat, geo.lon, existing.lat, existing.lon)
            if distance > 5.0:
                continue
            existing_names = tuple(
                filter(None, (existing.name, existing.name_ru, existing.name_kk))
            )
            same = max(
                _name_score(geo.name, existing_names),
                _name_score(existing.name, geo.names),
            )
            if same >= 0.5:
                duplicate = True
                break
        if duplicate:
            continue
        settlements.append(
            Settlement(
                source="geonames",
                source_id=f"geonames/{geo.geonameid}",
                name=geo.name,
                lat=geo.lat,
                lon=geo.lon,
                place=geo.place,
                name_ru=geo.name_ru,
                name_kk=geo.name_kk,
                region=geo.region,
                district=geo.district,
                population=geo.population,
                geonames_id=geo.geonameid,
            )
        )


def deduplicate(settlements: Sequence[Settlement]) -> list[Settlement]:
    """Убрать записи с одинаковым названием и координатами (до 4 знаков)."""
    seen: set[tuple[str, str, float, float]] = set()
    result: list[Settlement] = []
    for item in settlements:
        key = (item.place, normalize_name(item.name), round(item.lat, 4), round(item.lon, 4))
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


SCHEMA = """
CREATE TABLE IF NOT EXISTS settlements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    place TEXT NOT NULL,
    name TEXT NOT NULL,
    name_ru TEXT,
    name_kk TEXT,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    region TEXT,
    district TEXT,
    population INTEGER,
    osm_id TEXT,
    geonames_id TEXT,
    built_at TEXT NOT NULL,
    UNIQUE(source, source_id)
);
CREATE INDEX IF NOT EXISTS idx_settlements_region ON settlements(region);
CREATE INDEX IF NOT EXISTS idx_settlements_coords ON settlements(lat, lon);
"""


def write_database(settlements: Sequence[Settlement], output: Path) -> None:
    """Записать пункты в новую SQLite-базу (старый файл заменяется)."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    built_at = datetime.now(UTC).isoformat(timespec="seconds")
    with sqlite3.connect(output) as connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            """INSERT OR REPLACE INTO settlements
               (source, source_id, place, name, name_ru, name_kk, lat, lon,
                region, district, population, osm_id, geonames_id, built_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    item.source,
                    item.source_id,
                    item.place,
                    item.name,
                    item.name_ru,
                    item.name_kk,
                    item.lat,
                    item.lon,
                    item.region,
                    item.district,
                    item.population,
                    item.osm_id,
                    item.geonames_id,
                    built_at,
                )
                for item in settlements
            ],
        )
        connection.commit()


def collect_stats(database: Path) -> dict[str, object]:
    """Посчитать статистику: всего, по источникам, по областям, пропуски."""
    with sqlite3.connect(database) as connection:
        total = connection.execute("SELECT COUNT(*) FROM settlements").fetchone()[0]
        by_source = dict(
            connection.execute("SELECT source, COUNT(*) FROM settlements GROUP BY source")
        )
        by_region = list(
            connection.execute(
                """SELECT COALESCE(region, 'не указана') AS region_name, COUNT(*) AS cnt
                   FROM settlements GROUP BY region_name ORDER BY cnt DESC, region_name"""
            )
        )
        by_place = dict(
            connection.execute("SELECT place, COUNT(*) FROM settlements GROUP BY place")
        )
        missing_ru = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE name_ru IS NULL OR name_ru = ''"
        ).fetchone()[0]
        missing_kk = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE name_kk IS NULL OR name_kk = ''"
        ).fetchone()[0]
        missing_region = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE region IS NULL OR region = ''"
        ).fetchone()[0]
        missing_district = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE district IS NULL OR district = ''"
        ).fetchone()[0]
        missing_population = connection.execute(
            "SELECT COUNT(*) FROM settlements WHERE population IS NULL"
        ).fetchone()[0]

    return {
        "total": total,
        "by_source": by_source,
        "by_region": by_region,
        "by_place": by_place,
        "missing_name_ru": missing_ru,
        "missing_name_kk": missing_kk,
        "missing_region": missing_region,
        "missing_district": missing_district,
        "missing_population": missing_population,
    }


def print_stats(stats: Mapping[str, object]) -> None:
    """Вывести статистику в терминал."""
    print(f"\nВсего населённых пунктов: {stats['total']}")
    print("По источникам:")
    for source, count in sorted(stats["by_source"].items()):  # type: ignore[union-attr]
        print(f"  {source}: {count}")
    print("По типам:")
    for place, count in sorted(stats["by_place"].items()):  # type: ignore[union-attr]
        print(f"  {place}: {count}")
    print("\nПо областям:")
    for region, count in stats["by_region"]:  # type: ignore[union-attr]
        print(f"  {region}: {count}")
    print("\nПропуски:")
    print(f"  без названия на русском: {stats['missing_name_ru']}")
    print(f"  без названия на казахском: {stats['missing_name_kk']}")
    print(f"  без области: {stats['missing_region']}")
    print(f"  без района: {stats['missing_district']}")
    print(f"  без населения: {stats['missing_population']}")


def write_report(stats: Mapping[str, object], path: Path) -> None:
    """Сохранить статистику в JSON для документации."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(stats, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def _request_with_retry(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    attempts: int = 4,
    **kwargs: object,
) -> httpx.Response:
    """HTTP-запрос с повтором при 429/5xx и сетевых ошибках."""
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        delay = float(min(2**attempt, 30))
        try:
            response = client.request(method, url, **kwargs)
            if response.status_code == 200:
                return response
            if response.status_code in {429, 500, 502, 503, 504}:
                retry_after = response.headers.get("retry-after")
                delay = float(retry_after) if retry_after else min(2**attempt, 30)
                LOG.warning(
                    "HTTP %s от %s, повтор %s/%s через %.1f с",
                    response.status_code,
                    url,
                    attempt,
                    attempts,
                    delay,
                )
            else:
                response.raise_for_status()
        except (httpx.HTTPError, OSError, ValueError) as exc:
            last_error = exc
            delay = min(2**attempt, 30)
            LOG.warning(
                "Ошибка запроса к %s: %s, повтор %s/%s",
                url,
                type(exc).__name__,
                attempt,
                attempts,
            )
        time.sleep(delay)
    raise RuntimeError(f"Не удалось получить {url} после {attempts} попыток") from last_error


def _cached_bytes(
    client: httpx.Client,
    url: str,
    cache_dir: Path,
    filename: str,
    *,
    refresh: bool,
    method: str = "GET",
    **kwargs: object,
) -> bytes:
    """Скачать файл один раз и положить в локальный кэш."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / filename
    if path.exists() and not refresh:
        LOG.info("Использую кэш: %s", path.name)
        return path.read_bytes()
    content = _request_with_retry(client, method, url, **kwargs).content
    if not content:
        raise RuntimeError(f"Пустой ответ от {url}")
    path.write_bytes(content)
    return content


def fetch_osm(client: httpx.Client, cache_dir: Path, *, refresh: bool) -> Mapping[str, object]:
    """Получить пункты из OSM через Overpass (с перебором зеркал)."""
    cached = cache_dir / "osm_kz.json"
    if cached.exists() and not refresh:
        LOG.info("Использую кэш: %s", cached.name)
        return json.loads(cached.read_text(encoding="utf-8"))

    errors: list[str] = []
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            response = _request_with_retry(
                client, "POST", endpoint, attempts=2, data={"data": OVERPASS_QUERY}
            )
            payload = response.json()
            if not isinstance(payload, dict) or "elements" not in payload:
                raise ValueError("Некорректный ответ Overpass")
            if not payload["elements"]:
                raise ValueError("Overpass вернул пустой набор данных")
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            return payload
        except (RuntimeError, ValueError, httpx.HTTPError) as exc:
            errors.append(f"{endpoint}: {type(exc).__name__}")
            LOG.warning("Overpass-зеркало не сработало: %s", endpoint)
    raise RuntimeError("Не удалось получить данные OSM. Попробовано: " + "; ".join(errors))


def fetch_geonames(
    client: httpx.Client, cache_dir: Path, *, refresh: bool
) -> tuple[list[GeoNamesPlace], dict[str, str], dict[str, str]]:
    """Получить KZ.zip и коды административного деления GeoNames."""
    country_zip = _cached_bytes(
        client, f"{GEONAMES_BASE}/KZ.zip", cache_dir, "KZ.zip", refresh=refresh
    )
    admin1_text = _cached_bytes(
        client,
        f"{GEONAMES_BASE}/admin1CodesASCII.txt",
        cache_dir,
        "admin1CodesASCII.txt",
        refresh=refresh,
    ).decode("utf-8", errors="replace")
    admin2_text = _cached_bytes(
        client,
        f"{GEONAMES_BASE}/admin2Codes.txt",
        cache_dir,
        "admin2Codes.txt",
        refresh=refresh,
    ).decode("utf-8", errors="replace")

    admin1 = parse_admin_codes(admin1_text)
    admin2 = parse_admin_codes(admin2_text)
    with zipfile.ZipFile(io.BytesIO(country_zip)) as archive:
        if "KZ.txt" not in archive.namelist():
            raise RuntimeError("В KZ.zip нет файла KZ.txt")
        country_text = archive.read("KZ.txt").decode("utf-8", errors="replace")

    places: list[GeoNamesPlace] = []
    for line in country_text.splitlines():
        if place := parse_geonames_row(line, admin1, admin2):
            places.append(place)
    return places, admin1, admin2


def build_database(
    *,
    output: Path,
    cache_dir: Path,
    report: Path,
    refresh: bool = False,
) -> dict[str, object]:
    """Основной сценарий: загрузить данные, построить базу, вернуть статистику."""
    timeout = httpx.Timeout(240.0, connect=20.0)
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        osm_payload = fetch_osm(client, cache_dir, refresh=refresh)
        geo_places, _, _ = fetch_geonames(client, cache_dir, refresh=refresh)

    settlements = parse_osm_elements(osm_payload)
    LOG.info("Пунктов из OSM: %s", len(settlements))
    used_ids = enrich_from_geonames(settlements, geo_places)
    add_geonames_only(settlements, geo_places, used_ids)
    LOG.info("Пунктов после объединения с GeoNames: %s", len(settlements))
    settlements = deduplicate(settlements)
    LOG.info("Пунктов после удаления точных дублей: %s", len(settlements))

    write_database(settlements, output)
    stats = collect_stats(output)
    write_report(stats, report)
    return stats
