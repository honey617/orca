"""
DataAgent
---------
Responsible for fetching REAL marine data (never synthetic) from NOAA and
Copernicus Marine, and lightly caching it on disk so the collaborative
agents and the Streamlit UI aren't re-hitting public services on every
rerun. Every cached file records its real source + fetch timestamp so
provenance is always visible.
"""
from __future__ import annotations
import json
import os
import time
import datetime as dt
import pandas as pd

from config import CACHE_DIR, CACHE_TTL_SECONDS
from utils.noaa_client import (
    fetch_sst_timeseries, fetch_sst_climatology_offset, fetch_spatial_sst_gradient, NOAADataError
)
from utils.copernicus_client import fetch_chlorophyll, CopernicusDataError

os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_path(key: str) -> str:
    return os.path.join(CACHE_DIR, f"{key}.json")


def _read_cache(key: str):
    path = _cache_path(key)
    if not os.path.exists(path):
        return None
    if time.time() - os.path.getmtime(path) > CACHE_TTL_SECONDS:
        return None
    try:
        with open(path, "r") as f:
            payload = json.load(f)
        return payload
    except Exception:
        return None


def _write_cache(key: str, payload: dict):
    with open(_cache_path(key), "w") as f:
        json.dump(payload, f, default=str)


class DataAgent:
    """Fetches and caches real observational/satellite ocean data for a point."""

    def __init__(self, lat: float, lon: float):
        self.lat = round(lat, 3)
        self.lon = round(lon, 3)

    # ---- SST (NOAA, always available, no key) ---------------------------
    def get_sst(self, days: int = 30) -> dict:
        key = f"sst_{self.lat}_{self.lon}_{days}"
        cached = _read_cache(key)
        if cached:
            return cached

        result = {"source": "NOAA ERDDAP — OISST v2.1 (real satellite-blended SST)",
                  "fetched_at": dt.datetime.utcnow().isoformat() + "Z",
                  "ok": False, "data": None, "error": None,
                  "climatology_c": None}
        try:
            df = fetch_sst_timeseries(self.lat, self.lon, days=days)
            result["ok"] = True
            result["data"] = df.to_dict(orient="records")
            clim = fetch_sst_climatology_offset(self.lat, self.lon)
            result["climatology_c"] = clim
        except NOAADataError as e:
            result["error"] = str(e)

        _write_cache(key, result)
        return result

    # ---- Chlorophyll-a (Copernicus, needs free account) ------------------
    def get_chlorophyll(self, days: int = 30) -> dict:
        key = f"chl_{self.lat}_{self.lon}_{days}"
        cached = _read_cache(key)
        if cached:
            return cached

        result = {"source": "Copernicus Marine Service — global ocean-colour L4 chlorophyll-a",
                  "fetched_at": dt.datetime.utcnow().isoformat() + "Z",
                  "ok": False, "data": None, "error": None}
        try:
            df = fetch_chlorophyll(self.lat, self.lon, days=days)
            result["ok"] = True
            result["data"] = df.to_dict(orient="records")
        except CopernicusDataError as e:
            result["error"] = str(e)

        _write_cache(key, result)
        return result

    # ---- Spatial SST gradient (NOAA, real spatial front, not temporal) ---
    def get_spatial_gradient(self) -> dict:
        key = f"grad_{self.lat}_{self.lon}"
        cached = _read_cache(key)
        if cached:
            return cached

        result = {"source": "NOAA ERDDAP — OISST v2.1, two real grid points",
                   "fetched_at": dt.datetime.utcnow().isoformat() + "Z",
                   "ok": False, "data": None, "error": None}
        try:
            grad = fetch_spatial_sst_gradient(self.lat, self.lon)
            if grad is None:
                result["error"] = "Insufficient real grid coverage to compute a spatial gradient at this point."
            else:
                result["ok"] = True
                result["data"] = grad
        except Exception as e:
            result["error"] = str(e)

        _write_cache(key, result)
        return result

    def get_all(self, days: int = 30) -> dict:
        """Collaborative fan-out: gather everything this agent can provide."""
        return {
            "location": {"lat": self.lat, "lon": self.lon},
            "sst": self.get_sst(days=days),
            "chlorophyll": self.get_chlorophyll(days=days),
            "spatial_gradient": self.get_spatial_gradient(),
        }
