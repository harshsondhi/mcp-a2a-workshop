from __future__ import annotations

import sqlite3
from pathlib import Path

GH_PATH = Path(__file__).resolve().parent / "WEATHER_AGENT.db"

# name, state, latitude, longitude
CITIES = [
    ("Sydney", "NSW", -33.8688, 151.2093),
    ("Melbourne", "VIC", -37.8136, 144.9631),
    ("Brisbane", "QLD", -27.4698, 153.0251),
    ("Perth", "WA", -31.9505, 115.8605),
    ("Adelaide", "SA", -34.9285, 138.6007),
    ("Hobart", "TAS", -42.8821, 147.3272),
    ("Darwin", "NT", -12.4634, 130.8456),
    ("Canberra", "ACT", -35.2809, 149.1300),
]

def seed() -> Path:
    conn = sqlite3.connect(GH_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            state TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS temperature_alerts (
            city_name TEXT PRIMARY KEY,
            threshold_c REAL NOT NULL DEFAULT 35.0,
            enabled INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (city_name) REFERENCES cities(name)
        )
        """
    )
    cursor.executemany(
        "INSERT INTO cities (name, state, latitude, longitude) VALUES (?, ?, ?, ?)",
        CITIES,
    )

    conn.commit()
    conn.close()

    return GH_PATH

if __name__ == "__main__":
    db_path = seed()
    print(f"Database seeded at: {db_path}")