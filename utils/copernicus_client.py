"""
Thin client around the official `copernicusmarine` Python toolbox
(pip package). Pulls REAL satellite ocean-colour chlorophyll-a and
physics-model (currents / sea surface height) data.

Requires a free Copernicus Marine account: https://data.marine.copernicus.eu
Credentials are read from environment variables (see config.py) or from a
cached `copernicusmarine login` session — never hard-coded.
"""
from __future__ import annotations
import datetime as dt
import pandas as pd

from config import (
    COPERNICUS_CHL_DATASET_ID,
    COPERNICUS_PHY_DATASET_ID,
    COPERNICUS_USERNAME,
    COPERNICUS_PASSWORD,
)


class CopernicusDataError(RuntimeError):
    """Raised when Copernicus Marine cannot be reached, auth fails, or
    returns no data. Never silently substituted with fake data."""


def _credentials_available() -> bool:
    return bool(COPERNICUS_USERNAME and COPERNICUS_PASSWORD)


def fetch_chlorophyll(lat: float, lon: float, days: int = 30) -> pd.DataFrame:
    """
    Real chlorophyll-a concentration (mg/m^3) time series from Copernicus
    Marine's global ocean-colour product, subset to a single point.
    """
    if not _credentials_available():
        raise CopernicusDataError(
            "No Copernicus Marine credentials found. Set "
            "COPERNICUSMARINE_SERVICE_USERNAME / _PASSWORD env vars, or run "
            "`copernicusmarine login` once — see README for the free "
            "registration link."
        )

    import copernicusmarine as cm  # imported lazily so the app still runs
                                    # without this optional dependency path

    end = dt.date.today()
    start = end - dt.timedelta(days=days)

    try:
        ds = cm.open_dataset(
            dataset_id=COPERNICUS_CHL_DATASET_ID,
            username=COPERNICUS_USERNAME,
            password=COPERNICUS_PASSWORD,
            minimum_longitude=lon - 0.05,
            maximum_longitude=lon + 0.05,
            minimum_latitude=lat - 0.05,
            maximum_latitude=lat + 0.05,
            start_datetime=f"{start}T00:00:00",
            end_datetime=f"{end}T23:59:59",
        )
        var_name = "CHL" if "CHL" in ds.data_vars else list(ds.data_vars)[0]
        series = ds[var_name].mean(dim=[d for d in ("latitude", "longitude") if d in ds[var_name].dims])
        df = series.to_dataframe(name="chl_mg_m3").reset_index()
        df = df.rename(columns={"time": "date"})
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df = df.dropna(subset=["chl_mg_m3"])
        if df.empty:
            raise CopernicusDataError("Copernicus Marine returned no chlorophyll data for this location/range.")
        return df[["date", "chl_mg_m3"]].reset_index(drop=True)
    except CopernicusDataError:
        raise
    except Exception as e:
        raise CopernicusDataError(f"Copernicus Marine request failed: {e}") from e


def fetch_currents(lat: float, lon: float) -> dict | None:
    """
    Real sea-surface current speed/direction (latest available timestep)
    from Copernicus Marine's global physics analysis-forecast product.
    Returns None (not fabricated values) if unavailable.
    """
    if not _credentials_available():
        return None

    import copernicusmarine as cm

    try:
        ds = cm.open_dataset(
            dataset_id=COPERNICUS_PHY_DATASET_ID,
            username=COPERNICUS_USERNAME,
            password=COPERNICUS_PASSWORD,
            minimum_longitude=lon - 0.05,
            maximum_longitude=lon + 0.05,
            minimum_latitude=lat - 0.05,
            maximum_latitude=lat + 0.05,
        )
        latest = ds.isel(time=-1)
        u = float(latest["uo"].mean().values) if "uo" in latest else None
        v = float(latest["vo"].mean().values) if "vo" in latest else None
        if u is None or v is None:
            return None
        speed = (u ** 2 + v ** 2) ** 0.5
        return {"u_m_s": u, "v_m_s": v, "speed_m_s": speed}
    except Exception:
        return None
