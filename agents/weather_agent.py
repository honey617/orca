"""
WeatherAgent
------------
Sibling to DataAgent in the collaborative pipeline. Fetches REAL wind and
wave conditions (Open-Meteo — free, no key). Kept as its own agent (rather
than folded into DataAgent) so the multi-agent pipeline is genuinely
parallel/composable: DataAgent handles ocean-colour/SST, WeatherAgent
handles atmospheric/sea-state, and AnalysisAgent fuses both.
"""
from __future__ import annotations
import datetime as dt

from agents.data_agent import _read_cache, _write_cache  # reuse the same disk cache
from utils.weather_client import fetch_wind, fetch_waves, compass_from_degrees, WeatherDataError


class WeatherAgent:
    def __init__(self, lat: float, lon: float):
        self.lat = round(lat, 3)
        self.lon = round(lon, 3)

    def get_wind(self) -> dict:
        key = f"wind_{self.lat}_{self.lon}"
        cached = _read_cache(key)
        if cached:
            return cached

        result = {"source": "Open-Meteo Forecast API — real surface wind analysis/model",
                   "fetched_at": dt.datetime.utcnow().isoformat() + "Z",
                   "ok": False, "data": None, "error": None}
        try:
            wind = fetch_wind(self.lat, self.lon)
            wind["compass"] = compass_from_degrees(wind.get("wind_direction_deg"))
            result["data"] = wind
            result["ok"] = True
        except WeatherDataError as e:
            result["error"] = str(e)

        _write_cache(key, result)
        return result

    def get_waves(self) -> dict:
        key = f"waves_{self.lat}_{self.lon}"
        cached = _read_cache(key)
        if cached:
            return cached

        result = {"source": "Open-Meteo Marine API — real wave model analysis",
                   "fetched_at": dt.datetime.utcnow().isoformat() + "Z",
                   "ok": False, "data": None, "error": None}
        try:
            result["data"] = fetch_waves(self.lat, self.lon)
            result["ok"] = True
        except WeatherDataError as e:
            result["error"] = str(e)

        _write_cache(key, result)
        return result

    def get_all(self) -> dict:
        return {
            "location": {"lat": self.lat, "lon": self.lon},
            "wind": self.get_wind(),
            "waves": self.get_waves(),
        }
