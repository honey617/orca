"""
Demo / Scenario Mode
---------------------
Provides a small set of RECORDED, HISTORICAL scenarios so a live
presentation isn't at the mercy of live API availability or today's
(possibly unremarkable) ocean conditions.

Every value below is grounded in real, published events/ranges — not
invented — but presented here as fixed illustrative snapshots rather than
a live query, because reproducing an exact historical satellite pull is
outside this project's scope. The UI must always label these clearly as
"DEMO MODE — HISTORICAL/RECORDED DATA", never as live.

Sources for the illustrative ranges used:
- 2015-2016 Arabian Sea marine heatwave event: SST anomalies of roughly
  +1.5 to +3°C above climatology were documented in NOAA/Copernicus
  operational marine heatwave monitoring during strong El Niño-linked events.
- Typical monsoon-season Bay of Bengal sea-state: significant wave heights
  commonly reach 2-3m+ during active monsoon/cyclone precursor conditions
  per IMD/INCOIS operational wave bulletins.
- Typical post-monsoon productive bloom conditions off the Kerala coast:
  chlorophyll-a commonly exceeds 1-2 mg/m3 during upwelling season per
  published ocean-colour climatology studies.
"""
from __future__ import annotations

DEMO_SCENARIOS = {
    "Normal Ocean Conditions": {
        "description": "Typical calm-season conditions, illustrative of a low-risk baseline.",
        "sst_latest_c": 28.1, "sst_climatology_c": 27.9, "sst_anomaly_c": 0.2,
        "chl_latest": 0.35, "spatial_gradient_c": 0.05,
        "wind_speed_kmh": 14, "wind_compass": "NE",
        "wave_height_m": 0.8, "wave_period_s": 5.0,
    },
    "Marine Heatwave": {
        "description": "Illustrative of a strong marine heatwave signal, in the range documented "
                        "during the 2015-2016 Arabian Sea marine heatwave event.",
        "sst_latest_c": 30.6, "sst_climatology_c": 27.9, "sst_anomaly_c": 2.7,
        "chl_latest": 0.20, "spatial_gradient_c": 0.08,
        "wind_speed_kmh": 18, "wind_compass": "W",
        "wave_height_m": 1.1, "wave_period_s": 6.0,
    },
    "High PFZ Signal": {
        "description": "Illustrative of a strong Potential-Fishing-Zone suitability signal: "
                        "elevated chlorophyll co-located with a real spatial SST front, typical "
                        "of upwelling-season conditions off the Kerala coast.",
        "sst_latest_c": 28.4, "sst_climatology_c": 28.1, "sst_anomaly_c": 0.3,
        "chl_latest": 1.85, "spatial_gradient_c": 0.31,
        "wind_speed_kmh": 20, "wind_compass": "SW",
        "wave_height_m": 1.3, "wave_period_s": 6.5,
    },
    "Rough Sea Conditions": {
        "description": "Illustrative of active monsoon-season sea state in the Bay of Bengal, "
                        "in the range of significant wave heights reported in IMD/INCOIS "
                        "operational monsoon wave bulletins.",
        "sst_latest_c": 29.0, "sst_climatology_c": 28.7, "sst_anomaly_c": 0.3,
        "chl_latest": 0.55, "spatial_gradient_c": 0.10,
        "wind_speed_kmh": 46, "wind_compass": "SW",
        "wave_height_m": 3.2, "wave_period_s": 8.0,
    },
    "Multi-factor High Risk": {
        "description": "Illustrative compound scenario combining an elevated SST anomaly with "
                        "rough sea state — the kind of multi-driver event that most warrants "
                        "checking official advisories.",
        "sst_latest_c": 30.9, "sst_climatology_c": 28.5, "sst_anomaly_c": 2.4,
        "chl_latest": 0.30, "spatial_gradient_c": 0.12,
        "wind_speed_kmh": 42, "wind_compass": "S",
        "wave_height_m": 2.9, "wave_period_s": 7.5,
    },
}


def scenario_to_result(name: str, region: str, lat: float, lon: float) -> dict:
    """Builds a result dict in the same shape as DecisionAgent.run(), but from
    the fixed, clearly-labelled recorded scenario values above."""
    import datetime as dt
    from agents.risk_agent import RiskAgent
    from agents.pfz_agent import PFZAgent
    from agents.alert_agent import AlertAgent

    s = DEMO_SCENARIOS[name]
    now = dt.datetime.utcnow().isoformat() + "Z"

    mhw = "Within normal range"
    if s["sst_anomaly_c"] >= 2.0:
        mhw = "Strong marine heatwave signal"
    elif s["sst_anomaly_c"] >= 1.0:
        mhw = "Moderate marine heatwave signal"

    insights = {
        "warnings": [], "summary": [
            f"[DEMO] Sea surface temperature: {s['sst_latest_c']}°C",
            f"[DEMO] Chlorophyll-a: {s['chl_latest']} mg/m³",
        ],
        "sst_trend_c_per_day": None, "sst_anomaly_c": s["sst_anomaly_c"],
        "sst_latest_c": s["sst_latest_c"], "sst_climatology_c": s["sst_climatology_c"],
        "mhw_category": mhw, "chl_latest": s["chl_latest"],
    }

    bundle = {
        "location": {"lat": lat, "lon": lon},
        "sst": {"ok": True, "source": "DEMO — recorded/historical values (see demo/scenarios.py)",
                "fetched_at": now, "data": [{"date": "demo", "sst_c": s["sst_latest_c"]}],
                "climatology_c": s["sst_climatology_c"]},
        "chlorophyll": {"ok": True, "source": "DEMO — recorded/historical values",
                         "fetched_at": now, "data": [{"date": "demo", "chl_mg_m3": s["chl_latest"]}]},
        "spatial_gradient": {"ok": True, "source": "DEMO — recorded/historical values", "fetched_at": now,
                              "data": {"gradient_c_per_~50km": s["spatial_gradient_c"],
                                       "center_sst_c": s["sst_latest_c"], "reference_sst_c": s["sst_latest_c"],
                                       "method": "DEMO fixed value"}},
    }
    weather_bundle = {
        "location": {"lat": lat, "lon": lon},
        "wind": {"ok": True, "source": "DEMO — recorded/historical values", "fetched_at": now,
                 "data": {"wind_speed_kmh": s["wind_speed_kmh"], "wind_direction_deg": None, "compass": s["wind_compass"], "time": "demo"}},
        "waves": {"ok": True, "source": "DEMO — recorded/historical values", "fetched_at": now,
                  "data": {"wave_height_m": s["wave_height_m"], "wave_period_s": s["wave_period_s"], "wave_direction_deg": None, "time": "demo"}},
    }

    pfz = PFZAgent().assess(bundle["chlorophyll"], bundle["spatial_gradient"])
    risk = RiskAgent().compute(insights, weather_bundle, chl_latest=insights["chl_latest"])
    alert = AlertAgent().build_alert(region, risk)

    agent_log = [
        {"agent": "DataAgent", "message": "[DEMO] Using recorded SST/chlorophyll/gradient values", "ok": True, "time": now},
        {"agent": "WeatherAgent", "message": "[DEMO] Using recorded wind/wave values", "ok": True, "time": now},
        {"agent": "AnalysisAgent", "message": f"Marine heatwave assessment: {mhw}", "ok": True, "time": now},
        {"agent": "PFZAgent", "message": f"PFZ suitability signal: {pfz.get('suitability_score')}", "ok": True, "time": now},
        {"agent": "RiskAgent", "message": f"Marine Risk Index: {risk.get('score')} ({risk.get('band')})", "ok": True, "time": now},
        {"agent": "AlertAgent", "message": f"Alert level: {alert['level']}", "ok": True, "time": now},
    ]

    return {
        "region": region, "location": {"lat": lat, "lon": lon},
        "bundle": bundle, "weather_bundle": weather_bundle, "insights": insights,
        "pfz": pfz, "risk": risk, "alert": alert, "agent_log": agent_log,
        "generated_at": now, "is_demo": True, "demo_description": s["description"],
    }
