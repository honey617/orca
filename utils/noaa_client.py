"""
Thin client around NOAA ERDDAP's griddap REST API.
Fetches REAL satellite-blended Sea Surface Temperature (OISST v2.1).
No API key needed — ERDDAP is a fully public service.

Docs: https://coastwatch.pfeg.noaa.gov/erddap/griddap/documentation.html
"""
from __future__ import annotations
import io
import datetime as dt
import requests
import pandas as pd

from config import NOAA_ERDDAP_BASE, NOAA_SST_DATASET_ID


class NOAADataError(RuntimeError):
    """Raised when NOAA ERDDAP cannot be reached or returns no data."""


def fetch_sst_timeseries(lat: float, lon: float, days: int = 30, timeout: int = 20) -> pd.DataFrame:
    """
    Pull a real daily SST time series for the grid cell nearest (lat, lon)
    from NOAA's OISST v2.1 dataset via ERDDAP's griddap CSV interface.

    Returns a DataFrame with columns: date, sst_c
    Raises NOAADataError on any network/parse failure — callers must handle
    this and surface it honestly to the user rather than substituting
    fabricated numbers.
    """
    end = dt.date.today()
    start = end - dt.timedelta(days=days)

    # ERDDAP griddap query syntax: dataset.csv?var[(time)][(lat)][(lon)]
    url = (
        f"{NOAA_ERDDAP_BASE}/griddap/{NOAA_SST_DATASET_ID}.csv"
        f"?sst[({start}T00:00:00Z):1:({end}T00:00:00Z)]"
        f"[({lat}):1:({lat})][({lon}):1:({lon})]"
    )

    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise NOAADataError(f"Could not reach NOAA ERDDAP: {e}") from e

    try:
        # First data row is units, skip it
        df = pd.read_csv(io.StringIO(resp.text), skiprows=[1])
        df = df.rename(columns={"time": "date", "sst": "sst_c"})
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df = df.dropna(subset=["sst_c"])
        if df.empty:
            raise NOAADataError("NOAA ERDDAP returned no valid SST rows for this location/date range.")
        return df[["date", "sst_c"]].reset_index(drop=True)
    except NOAADataError:
        raise
    except Exception as e:
        raise NOAADataError(f"Could not parse NOAA ERDDAP response: {e}") from e


def fetch_sst_climatology_offset(lat: float, lon: float, years_back: int = 5, timeout: int = 20) -> float | None:
    """
    Approximate a 'normal' SST for today's day-of-year by averaging the same
    calendar week across `years_back` real historical years from OISST.
    Returns the climatological mean in °C, or None if unavailable.
    """
    today = dt.date.today()
    samples = []
    for y in range(1, years_back + 1):
        try:
            target = today.replace(year=today.year - y)
        except ValueError:
            continue  # Feb 29 edge case
        window_start = target - dt.timedelta(days=3)
        window_end = target + dt.timedelta(days=3)
        url = (
            f"{NOAA_ERDDAP_BASE}/griddap/{NOAA_SST_DATASET_ID}.csv"
            f"?sst[({window_start}T00:00:00Z):1:({window_end}T00:00:00Z)]"
            f"[({lat}):1:({lat})][({lon}):1:({lon})]"
        )
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text), skiprows=[1])
            df = df.rename(columns={"sst": "sst_c"}).dropna(subset=["sst_c"])
            if not df.empty:
                samples.append(df["sst_c"].mean())
        except Exception:
            continue  # skip a bad year, don't fabricate data for it

    if not samples:
        return None
    return sum(samples) / len(samples)


def fetch_sst_point(lat: float, lon: float, timeout: int = 20) -> float | None:
    """Real single-point latest SST reading (used to build a real spatial gradient)."""
    end = dt.date.today()
    start = end - dt.timedelta(days=3)
    url = (
        f"{NOAA_ERDDAP_BASE}/griddap/{NOAA_SST_DATASET_ID}.csv"
        f"?sst[({start}T00:00:00Z):1:({end}T00:00:00Z)]"
        f"[({lat}):1:({lat})][({lon}):1:({lon})]"
    )
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text), skiprows=[1])
        df = df.rename(columns={"sst": "sst_c"}).dropna(subset=["sst_c"])
        if df.empty:
            return None
        return float(df["sst_c"].iloc[-1])
    except Exception:
        return None


def fetch_spatial_sst_gradient(lat: float, lon: float, offset_deg: float = 0.5) -> dict | None:
    """
    Real SPATIAL SST gradient (not a temporal trend). Samples two real OISST
    grid points ~offset_deg apart (roughly 50km at these latitudes) and
    returns the magnitude in °C per 50km. This is distinct from — and more
    scientifically correct than — a time-series trend for detecting fronts.
    Returns None (never a fabricated number) if either point is unavailable.
    """
    center = fetch_sst_point(lat, lon)
    east = fetch_sst_point(lat, lon + offset_deg)
    if center is None or east is None:
        return None
    gradient_c = abs(east - center)
    return {
        "gradient_c_per_~50km": round(gradient_c, 3),
        "center_sst_c": round(center, 2),
        "reference_sst_c": round(east, 2),
        "method": f"Real OISST point sample at ({lat},{lon}) vs ({lat},{round(lon+offset_deg,3)})",
    }
