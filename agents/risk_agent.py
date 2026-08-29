"""
RiskAgent
---------
Computes the unified "Marine Risk Index" (0-100) from real observed
variables. Every weight below is documented here — nothing is an
undisclosed magic number. This is a heuristic composite index (clearly
labelled as such throughout the UI), not a validated scientific risk
model, and it is explicitly NOT a substitute for official marine/weather
advisories.

Sub-scores (each 0-100, higher = more risk):
  Heat Risk       — SST anomaly vs climatology + marine heatwave category
  Ocean Risk      — wave height + wave period (sea state)
  Weather Risk    — wind speed
  Ecosystem Risk  — chlorophyll extremes (bloom/collapse) as an ecosystem
                    stress proxy — a supporting signal, not a primary driver

Composite weights (documented, sums to 1.0):
  Heat Risk       35%   — most directly tied to marine heatwave impacts
  Ocean Risk      30%   — sea-state is the most immediate safety hazard
  Weather Risk    25%   — wind compounds sea state and its own hazard
  Ecosystem Risk  10%   — supporting/contextual signal only
"""
from __future__ import annotations

WEIGHTS = {"heat": 0.35, "ocean": 0.30, "weather": 0.25, "ecosystem": 0.10}


def _band(score: float) -> str:
    if score <= 20:
        return "Very Low"
    if score <= 40:
        return "Low"
    if score <= 60:
        return "Moderate"
    if score <= 80:
        return "High"
    return "Critical"


def _heat_score(sst_anomaly_c, mhw_category) -> tuple[float | None, str]:
    if sst_anomaly_c is None:
        return None, "SST anomaly unavailable"
    # 0°C anomaly -> 0 risk, +3°C or worse -> 100 risk, linear, floored at 0
    score = max(0.0, min(100.0, (sst_anomaly_c / 3.0) * 100))
    reason = f"SST anomaly {sst_anomaly_c:+.2f}°C ({mhw_category or 'n/a'})"
    return round(score, 1), reason


def _ocean_score(wave_height_m, wave_period_s) -> tuple[float | None, str]:
    if wave_height_m is None:
        return None, "Wave data unavailable"
    # 0m -> 0 risk, 4m+ -> 100 risk (rough small-craft caution threshold ~1.25m,
    # rough sea ~2.5m, high sea ~4m+ per standard sea-state scales)
    score = max(0.0, min(100.0, (wave_height_m / 4.0) * 100))
    reason = f"Wave height {wave_height_m:.1f} m"
    if wave_period_s:
        reason += f", period {wave_period_s:.1f}s"
    return round(score, 1), reason


def _weather_score(wind_speed_kmh) -> tuple[float | None, str]:
    if wind_speed_kmh is None:
        return None, "Wind data unavailable"
    # 0 km/h -> 0 risk, 60 km/h+ (gale-force, ~33kt) -> 100 risk
    score = max(0.0, min(100.0, (wind_speed_kmh / 60.0) * 100))
    reason = f"Wind speed {wind_speed_kmh:.0f} km/h"
    return round(score, 1), reason


def _ecosystem_score(chl_mg_m3) -> tuple[float | None, str]:
    if chl_mg_m3 is None:
        return None, "Chlorophyll data unavailable"
    # Ecosystem stress proxy: both very low (<0.1, oligotrophic collapse) and
    # very high (>5, bloom) chlorophyll are flagged; a comfortable mid-range
    # (~0.3-2 mg/m3) scores low. This is a simple U-shaped heuristic.
    if chl_mg_m3 < 0.1:
        score = 70.0
        reason = f"Chlorophyll very low ({chl_mg_m3:.2f} mg/m³) — possible low productivity"
    elif chl_mg_m3 > 5.0:
        score = 70.0
        reason = f"Chlorophyll very high ({chl_mg_m3:.2f} mg/m³) — possible bloom event"
    else:
        score = max(0.0, 30.0 - chl_mg_m3 * 10)
        reason = f"Chlorophyll {chl_mg_m3:.2f} mg/m³ — within typical productive range"
    return round(score, 1), reason


class RiskAgent:
    def compute(self, insights: dict, weather_bundle: dict, chl_latest: float | None = None) -> dict:
        """
        insights: output of AnalysisAgent.analyze()
        weather_bundle: output of WeatherAgent.get_all()
        chl_latest: most recent chlorophyll-a reading (mg/m3), if available
        """
        heat, heat_reason = _heat_score(insights.get("sst_anomaly_c"), insights.get("mhw_category"))

        wave_block = weather_bundle.get("waves", {})
        wave_data = wave_block.get("data") or {}
        ocean, ocean_reason = _ocean_score(wave_data.get("wave_height_m"), wave_data.get("wave_period_s"))

        wind_block = weather_bundle.get("wind", {})
        wind_data = wind_block.get("data") or {}
        weather, weather_reason = _weather_score(wind_data.get("wind_speed_kmh"))

        eco, eco_reason = _ecosystem_score(chl_latest)

        components = {"heat": heat, "ocean": ocean, "weather": weather, "ecosystem": eco}
        reasons = {"heat": heat_reason, "ocean": ocean_reason, "weather": weather_reason, "ecosystem": eco_reason}

        available = {k: v for k, v in components.items() if v is not None}
        if not available:
            return {
                "score": None, "band": "Unknown", "components": components, "reasons": reasons,
                "confidence": 0, "data_quality": "LIMITED",
                "why": ["No real data sources were available to compute a risk index."],
            }

        # Renormalize weights over only the available components, so missing
        # sources reduce confidence rather than silently zeroing the score.
        used_weight = sum(WEIGHTS[k] for k in available)
        composite = sum(available[k] * WEIGHTS[k] for k in available) / used_weight
        composite = round(composite, 1)

        confidence = round(used_weight * 100)  # simple, documented: confidence = fraction of weighted evidence present
        data_quality = "HIGH" if confidence >= 85 else ("MODERATE" if confidence >= 50 else "LIMITED")

        why = [reasons[k] for k in ("heat", "ocean", "weather", "ecosystem") if components[k] is not None]

        return {
            "score": composite,
            "band": _band(composite),
            "components": components,
            "reasons": reasons,
            "confidence": confidence,
            "data_quality": data_quality,
            "why": why,
            "weights_used": WEIGHTS,
        }
