"""
DecisionAgent
-------------
The orchestrator. Calls DataAgent, WeatherAgent, AnalysisAgent, PFZAgent,
RiskAgent, and AlertAgent in sequence, logging each step (for the Mission
Control view), and assembles the final decision-support bundle used by
both the dashboard and the report generator.
"""
from __future__ import annotations
import datetime as dt

from agents.data_agent import DataAgent
from agents.weather_agent import WeatherAgent
from agents.analysis_agent import AnalysisAgent
from agents.pfz_agent import PFZAgent
from agents.risk_agent import RiskAgent
from agents.alert_agent import AlertAgent


class DecisionAgent:
    def run(self, region: str, lat: float, lon: float, days: int = 30) -> dict:
        log = []

        def step(agent, message, ok=True):
            log.append({
                "agent": agent,
                "message": message,
                "ok": ok,
                "time": dt.datetime.utcnow().isoformat() + "Z",
            })

        data_agent = DataAgent(lat, lon)
        bundle = data_agent.get_all(days=days)
        step("DataAgent", f"SST {'retrieved' if bundle['sst']['ok'] else 'unavailable'} (NOAA OISST)", bundle["sst"]["ok"])
        step("DataAgent", f"Chlorophyll {'retrieved' if bundle['chlorophyll']['ok'] else 'unavailable'} (Copernicus)", bundle["chlorophyll"]["ok"])
        step("DataAgent", f"Spatial SST gradient {'computed' if bundle['spatial_gradient']['ok'] else 'unavailable'}", bundle["spatial_gradient"]["ok"])

        weather_agent = WeatherAgent(lat, lon)
        weather_bundle = weather_agent.get_all()
        step("WeatherAgent", f"Wind {'retrieved' if weather_bundle['wind']['ok'] else 'unavailable'} (Open-Meteo)", weather_bundle["wind"]["ok"])
        step("WeatherAgent", f"Waves {'retrieved' if weather_bundle['waves']['ok'] else 'unavailable'} (Open-Meteo Marine)", weather_bundle["waves"]["ok"])

        insights = AnalysisAgent().analyze(bundle)
        step("AnalysisAgent", "SST anomaly + trend calculated" if insights.get("sst_anomaly_c") is not None else "SST anomaly unavailable",
             insights.get("sst_anomaly_c") is not None)
        step("AnalysisAgent", f"Marine heatwave assessment: {insights.get('mhw_category') or 'n/a'}", bool(insights.get("mhw_category")))

        pfz = PFZAgent().assess(bundle["chlorophyll"], bundle["spatial_gradient"])
        step("PFZAgent", f"PFZ suitability signal: {pfz.get('suitability_score')} (confidence {pfz.get('confidence_pct')}%)",
             pfz.get("suitability_score") is not None)

        risk = RiskAgent().compute(insights, weather_bundle, chl_latest=insights.get("chl_latest"))
        step("RiskAgent", f"Marine Risk Index: {risk.get('score')} ({risk.get('band')})", risk.get("score") is not None)

        alert = AlertAgent().build_alert(region, risk)
        step("AlertAgent", f"Alert level: {alert['level']}", True)

        step("ChatAgent", "Ready to explain results in the selected chat mode", True)

        return {
            "region": region,
            "location": {"lat": lat, "lon": lon},
            "bundle": bundle,
            "weather_bundle": weather_bundle,
            "insights": insights,
            "pfz": pfz,
            "risk": risk,
            "alert": alert,
            "agent_log": log,
            "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        }

    # ---- Intelligence report (markdown, downloadable) --------------------
    def build_report_markdown(self, result: dict) -> str:
        r = result
        risk = r["risk"]
        insights = r["insights"]
        pfz = r["pfz"]
        alert = r["alert"]
        bundle = r["bundle"]
        weather = r["weather_bundle"]

        lines = []
        lines.append(f"# ORCA Marine Intelligence Report")
        lines.append(f"**Region:** {r['region']}  ")
        lines.append(f"**Coordinates:** {r['location']['lat']}, {r['location']['lon']}  ")
        lines.append(f"**Generated (UTC):** {r['generated_at']}  ")
        lines.append("")
        lines.append("> ORCA provides experimental marine intelligence and decision-support "
                      "indicators derived from available environmental datasets. It does not "
                      "replace official weather, maritime, fisheries or disaster-management "
                      "advisories.")
        lines.append("")
        lines.append("## Executive Summary")
        lines.append(f"- **Marine Risk Index:** {risk.get('score')} / 100 ({risk.get('band')})")
        lines.append(f"- **Confidence:** {risk.get('confidence')}% ({risk.get('data_quality')} data quality)")
        lines.append(f"- **Alert level:** {alert['icon']} {alert['level']}")
        lines.append(f"- **PFZ Suitability Signal:** {pfz.get('suitability_score')} / 100 (confidence {pfz.get('confidence_pct')}%)")
        lines.append("")
        lines.append("## Observations")
        sst_data = bundle["sst"].get("data") or []
        lines.append(f"- Sea Surface Temperature: {insights.get('sst_latest_c', 'N/A')}°C "
                      f"(climatology: {insights.get('sst_climatology_c', 'N/A')}°C, "
                      f"anomaly: {insights.get('sst_anomaly_c', 'N/A')}°C)")
        lines.append(f"- Chlorophyll-a: {insights.get('chl_latest', 'N/A')} mg/m³")
        wind_data = weather["wind"].get("data") or {}
        wave_data = weather["waves"].get("data") or {}
        lines.append(f"- Wind: {wind_data.get('wind_speed_kmh', 'N/A')} km/h, direction {wind_data.get('compass', 'N/A')}")
        lines.append(f"- Wave height: {wave_data.get('wave_height_m', 'N/A')} m, period {wave_data.get('wave_period_s', 'N/A')} s")
        lines.append("")
        lines.append("## Risk Breakdown")
        for k, v in risk.get("components", {}).items():
            lines.append(f"- {k.title()} Risk: {v if v is not None else 'unavailable'}")
        lines.append("")
        lines.append("## Why This Assessment")
        for w in risk.get("why", []):
            lines.append(f"- {w}")
        lines.append("")
        lines.append("## PFZ Indicators")
        for ind in pfz.get("indicators", []):
            lines.append(f"- {ind}")
        lines.append(f"\n_{pfz.get('disclaimer', '')}_")
        lines.append("")
        lines.append("## Data Provenance")
        lines.append(f"- SST source: {bundle['sst'].get('source')} — fetched {bundle['sst'].get('fetched_at')}")
        lines.append(f"- Chlorophyll source: {bundle['chlorophyll'].get('source')} — fetched {bundle['chlorophyll'].get('fetched_at')}")
        lines.append(f"- Wind source: {weather['wind'].get('source')} — fetched {weather['wind'].get('fetched_at')}")
        lines.append(f"- Wave source: {weather['waves'].get('source')} — fetched {weather['waves'].get('fetched_at')}")
        lines.append("")
        lines.append("## Disclaimer")
        lines.append(alert.get("not_official", ""))

        return "\n".join(lines)
