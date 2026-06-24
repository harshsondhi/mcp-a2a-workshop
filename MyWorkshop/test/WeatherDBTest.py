



"""Unit tests for weather workshop (no live servers required)."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data.CreateDB import CITIES, GH_PATH as DB_PATH, seed


@pytest.fixture(scope="module", autouse=True)
def _fresh_db():
    if DB_PATH.exists():
        DB_PATH.unlink()
    seed()
    yield


def test_db_has_cities():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM cities")
    count = cur.fetchone()[0]
    conn.close()
    assert count == len(CITIES)


def test_weather_label():
    from WeatherMCP import _weather_label

    assert _weather_label(0) == "Clear sky"
    assert _weather_label(95) == "Thunderstorm"


def test_lookup_city_row():
    from WeatherMCP import _lookup_city_row

    row = _lookup_city_row("sydney")
    assert row is not None
    assert row[0] == "Sydney"
    assert _lookup_city_row("Atlantis") is None
