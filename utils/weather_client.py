"""
Open-Meteo client — REAL wind data (standard forecast API) and REAL wave
data (Marine Weather API). Both are free, public, and require no API key.
Open-Meteo blends real observational analyses with numerical weather/wave
model output — this is genuine meteorological/oceanographic data, not a
synthetic or mocked feed.

Docs: https://open-meteo.com/en/docs  |  https://open-meteo.com/en/docs/marine-weather-api
"""
from __future__ import annotations
import requests

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"


class WeatherDataError(RuntimeError):
    """Raised when Open-Meteo cannot be reached or returns no usable data."""


def fetch_wind(lat: float, lon: float, timeout: int = 15) -> dict:
    """Real current wind speed (km/h) + direction (deg) at the surface."""
    params = {
        "latitude": lat, "longitude": lon,
        "current": "wind_speed_10m,wind_direction_10m",
        "timezone": "auto",
    }
    try:
        resp = requests.get(WEATHER_URL, params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        current = payload.get("current", {})
        if "wind_speed_10m" not in current:
            raise WeatherDataError("Open-Meteo response missing wind fields.")
        return {
            "wind_speed_kmh": current["wind_speed_10m"],
            "wind_direction_deg": current.get("wind_direction_10m"),
            "time": current.get("time"),
        }
    except requests.RequestException as e:
        raise WeatherDataError(f"Could not reach Open-Meteo weather API: {e}") from e
    except WeatherDataError:
        raise
    except Exception as e:
        raise WeatherDataError(f"Could not parse Open-Meteo weather response: {e}") from e


def fetch_waves(lat: float, lon: float, timeout: int = 15) -> dict:
    """Real current significant wave height (m) + period (s) from Open-Meteo Marine."""
    params = {
        "latitude": lat, "longitude": lon,
        "current": "wave_height,wave_period,wave_direction",
        "timezone": "auto",
    }
    try:
        resp = requests.get(MARINE_URL, params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        current = payload.get("current", {})
        if "wave_height" not in current or current.get("wave_height") is None:
            raise WeatherDataError("Open-Meteo Marine has no wave data for this point (often true far from open ocean grids).")
        return {
            "wave_height_m": current["wave_height"],
            "wave_period_s": current.get("wave_period"),
            "wave_direction_deg": current.get("wave_direction"),
            "time": current.get("time"),
        }
    except requests.RequestException as e:
        raise WeatherDataError(f"Could not reach Open-Meteo Marine API: {e}") from e
    except WeatherDataError:
        raise
    except Exception as e:
        raise WeatherDataError(f"Could not parse Open-Meteo Marine response: {e}") from e


def compass_from_degrees(deg) -> str:
    if deg is None:
        return "—"
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return dirs[round(deg / 45) % 8]
