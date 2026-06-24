from __future__ import annotations    

import asyncio
import sqlite3
from pathlib import Path
import os

import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


DB_PATH = Path(__file__).resolve().parent / "data" / "WEATHER_AGENT.db"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"


app = FastMCP(
    name="Weather Agent",
    instructions="A simple weather agent that provides weather information for Australian cities.",
    host="0.0.0.0",
    port=8300,
    stateless_http=True,
    )
    
WEATHER_DESCRIPTIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


class CityInfo(BaseModel):
    name: str = ""
    state: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    found: bool = False


class CurrentWeather(BaseModel):
    city: str = ""
    temperature_c: float | None = None
    feels_like_c: float | None = None
    humidity_pct: int | None = None
    wind_speed_kmh: float | None = None
    conditions: str = ""
    error: str = ""


class DailyForecast(BaseModel):
    date: str
    temp_max_c: float
    temp_min_c: float
    conditions: str


class WeatherForecast(BaseModel):
    city: str = ""
    days: list[DailyForecast] = Field(default_factory=list)
    error: str = ""


class AlertStatus(BaseModel):
    city: str = ""
    threshold_c: float | None = None
    enabled: bool = False
    status: str = "not_found"
    
    
    
def _connect() -> sqlite3.Connection:
    """Connect to the SQLite database."""
    return sqlite3.connect(DB_PATH, check_same_thread=False)    


def _lookup_city_row(city: str) -> tuple | None:
    """Lookup a city in the database and return its row."""
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name, state, latitude, longitude FROM cities WHERE LOWER(name) = LOWER(?)",
        (city.strip(),),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def _weather_label(code: int | None) -> str:
    """Return a human-readable weather description for a given code."""
    if code is None:
        return "Unknown"
    return WEATHER_DESCRIPTIONS.get(code, f"Weather code {code}")



@app.tool(
    name="get_current_weather",
    description="Get the current weather for a given city.",
)
async def get_current_weather(city: str) -> CurrentWeather:
    """Get the current weather for a given city."""
    row = _lookup_city_row(city)
    if not row:
        return CurrentWeather(city=city, error="City not found")

    name, _, lat, lon = row
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "wind_speed_unit": "kmh",
        "timezone": "Australia/Sydney",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(OPEN_METEO, params=params)
        response.raise_for_status()
        data = response.json()

    current = data.get("current", {})
    return CurrentWeather(
        city=name,
        temperature_c=current.get("temperature_2m"),
        feels_like_c=current.get("apparent_temperature"),
        humidity_pct=current.get("relative_humidity_2m"),
        wind_speed_kmh=current.get("wind_speed_10m"),
        conditions=_weather_label(current.get("weather_code")),
    )
    
    
    
@app.tool(
    name="get_weather_forecast",
    description="Get a multi-day weather forecast for an Australian city using Open-Meteo.",
)
async def get_weather_forecast(city: str, days: int = 3) -> WeatherForecast:
    row = _lookup_city_row(city)
    if not row:
        return WeatherForecast(city=city, error="City not found in database")

    name, _, lat, lon = row
    days = max(1, min(days, 7))
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,weather_code",
        "forecast_days": days,
        "timezone": "Australia/Sydney",
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(OPEN_METEO, params=params)
        response.raise_for_status()
        data = response.json()

    daily = data.get("daily", {})
    dates = daily.get("time", [])
    highs = daily.get("temperature_2m_max", [])
    lows = daily.get("temperature_2m_min", [])
    codes = daily.get("weather_code", [])

    forecast_days = [
        DailyForecast(
            date=dates[i],
            temp_max_c=highs[i],
            temp_min_c=lows[i],
            conditions=_weather_label(codes[i]),
        )
        for i in range(min(len(dates), days))
    ]
    return WeatherForecast(city=name, days=forecast_days)    

@app.tool(
    name="lookup_city",
    description="Look up an Australian city by name and return its state and coordinates.",
)
async def lookup_city(city: str) -> CityInfo:
    row = _lookup_city_row(city)
    if not row:
        return CityInfo(found=False)
    name, state, lat, lon = row
    return CityInfo(name=name, state=state, latitude=lat, longitude=lon, found=True)


@app.tool(
    name="set_temperature_alert",
    description="Set a high-temperature alert threshold (°C) for a city in the local database.",
)
async def set_temperature_alert(city: str, threshold_c: float) -> AlertStatus:
    row = _lookup_city_row(city)
    if not row:
        return AlertStatus(city=city, status="not_found")
    
    name = row[0]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO temperature_alerts (city_name, threshold_c, enabled)
        VALUES (?, ?, 1)
        ON CONFLICT(city_name) DO UPDATE SET threshold_c=excluded.threshold_c, enabled=1
        """,
        (name, threshold_c),
    )
    conn.commit()
    conn.close()
    return AlertStatus(city=name, status="ok")  

    
@app.tool(
    name="get_temperature_alert",
    description="Get the saved high-temperature alert for a city.",
)
async def get_temperature_alert(city: str) -> AlertStatus:
    row = _lookup_city_row(city)
    if not row:
        return AlertStatus(city=city, status="not_found")
    
    name = row[0]
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT threshold_c, enabled FROM temperature_alerts WHERE city_name = ?",
        (name,),
    )
    alert_row = cursor.fetchone()
    conn.close()

    if alert_row:
        threshold_c, enabled = alert_row
        return AlertStatus(city=name, threshold_c=threshold_c, enabled=bool(enabled), status="ok")
    else:
        return AlertStatus(
            city = name, 
            threshold_c = alert_row[0] if alert_row else None,
            enabled = bool(alert_row[1]) if alert_row else False,
            status="active" if alert_row[1] else "disabled",
        )
        
        
        
        
class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        body = await request.body()
        if body:
            print(f"DEBUG MCP Body: {body.decode()}")

        async def receive():
            return {"type": "http.request", "body": body}

        new_request = Request(request.scope, receive=receive)
        provided = request.headers.get("x-api-key")
        expected = os.environ.get("mcp_api_key", "dummykey:cb29809b-86dc-4d01-bc72-fe9e883ef883")
        if provided != expected:
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return await call_next(new_request)        
    
    
    
    

async def main() -> None:
    import uvicorn
    print("Weather MCP server: http://0.0.0.0:8300/mcp")
    starlette_app = app.streamable_http_app()
    starlette_app.add_middleware(APIKeyMiddleware)
    config = uvicorn.Config(starlette_app, host="0.0.0.0", port=8300, log_level="warning")
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())    