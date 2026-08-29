"""
ORCA — Marine EcOsystem Reasoning with Collaborative Agents
Central configuration: real data endpoints, regions, thresholds.
No synthetic/mock data is generated anywhere in this project — every number
shown in the UI is pulled live from NOAA ERDDAP or Copernicus Marine Service,
or is a deterministic calculation (climatology anomaly, PFZ score, etc.)
derived directly from that real data.
"""
import os

# ---------------------------------------------------------------------------
# NOAA ERDDAP — free, public, NO API key required.
# We use the global 1/4-degree daily Optimum Interpolation Sea Surface
# Temperature (OISST v2.1) dataset served on NOAA CoastWatch ERDDAP, plus
# NDBC buoy real-time observations.
# ---------------------------------------------------------------------------
NOAA_ERDDAP_BASE = "https://coastwatch.pfeg.noaa.gov/erddap"
NOAA_SST_DATASET_ID = "ncdcOisst21Agg_LonPM180"     # NOAA OISST v2.1 (real satellite+in-situ blended SST)
NOAA_WAVE_DATASET_ID = "erdlasFnWpsst6day"           # fallback if a region has no buoy coverage
NDBC_REALTIME_BASE = "https://www.ndbc.noaa.gov/data/realtime2"  # live buoy .txt feeds (no key)

# ---------------------------------------------------------------------------
# Copernicus Marine Service — free account required (register at
# https://data.marine.copernicus.eu). Credentials are read from environment
# variables so they are never hard-coded:
#   COPERNICUSMARINE_SERVICE_USERNAME
#   COPERNICUSMARINE_SERVICE_PASSWORD
# or from a local `copernicusmarine login` session cache.
# ---------------------------------------------------------------------------
COPERNICUS_CHL_DATASET_ID = "cmems_obs-oc_glo_bgc-plankton_my_l4-multi-4km_P1D"   # chlorophyll-a, real satellite ocean colour
COPERNICUS_PHY_DATASET_ID = "cmems_mod_glo_phy_anfc_0.083deg_P1D-m"               # currents / sea surface height, physics reanalysis-forecast

COPERNICUS_USERNAME = os.environ.get("COPERNICUSMARINE_SERVICE_USERNAME", "")
COPERNICUS_PASSWORD = os.environ.get("COPERNICUSMARINE_SERVICE_PASSWORD", "")

# ---------------------------------------------------------------------------
# Anthropic Claude API (optional) — used by the ChatAgent for fluent natural
# language generation. If no key is set, ChatAgent falls back to a robust
# template-based responder that is still fully grounded in the real fetched
# data (never invents numbers either way).
# ---------------------------------------------------------------------------
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# ---------------------------------------------------------------------------
# Preset coastal regions of interest (India-focused, since SIH26176 is an
# ISRO problem statement) — just lat/lon centres, nothing about ocean state
# is hard-coded here.
# ---------------------------------------------------------------------------
REGIONS = {
    "Mumbai Coast (Arabian Sea)":      {"lat": 18.95, "lon": 69.50},
    "Chennai Coast (Bay of Bengal)":   {"lat": 13.00, "lon": 81.20},
    "Kochi / Kerala Coast":            {"lat": 9.90,  "lon": 75.80},
    "Visakhapatnam Coast":             {"lat": 17.70, "lon": 83.60},
    "Goa Coast":                       {"lat": 15.30, "lon": 73.30},
    "Gujarat / Kutch Coast":           {"lat": 22.30, "lon": 68.80},
    "Andaman Sea":                     {"lat": 11.50, "lon": 92.80},
    "Custom":                          {"lat": 15.0,  "lon": 75.0},
}

# Nearby real NDBC-style buoys are US-centric; for Indian waters we rely on
# the OISST gridded satellite product (still 100% real observational data,
# just gridded rather than point-buoy).
CACHE_DIR = os.path.join(os.path.dirname(__file__), "data", "cache")
CACHE_TTL_SECONDS = 60 * 30  # 30 minutes — avoid hammering public services

# Marine heatwave / anomaly thresholds (deg C above climatology) — standard
# thresholds used in operational marine heatwave detection literature.
MHW_MODERATE_THRESHOLD = 1.0
MHW_STRONG_THRESHOLD = 2.0

# Simple, transparent Potential-Fishing-Zone heuristic weights (mirrors the
# logic INCOIS PFZ advisories use conceptually: SST fronts + chlorophyll
# concentration indicate zones where nutrients concentrate and fish
# congregate). This is a documented heuristic, not a black box.
PFZ_CHL_THRESHOLD_MG_M3 = 0.5
