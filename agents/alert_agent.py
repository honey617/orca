"""
AlertAgent
----------
Turns a RiskAgent assessment into a structured, human-readable alert.
Always explicitly labelled as an "ORCA analytical indication" and
distinguished from an "Official Advisory" issued by IMD/INCOIS/Coast Guard.
"""
from __future__ import annotations
import datetime as dt


class AlertAgent:
    def build_alert(self, region: str, risk: dict) -> dict:
        band = risk.get("band", "Unknown")
        score = risk.get("score")

        level_map = {
            "Very Low": ("🟢", "LOW"),
            "Low": ("🟢", "LOW"),
            "Moderate": ("🟡", "MODERATE"),
            "High": ("🟠", "HIGH"),
            "Critical": ("🔴", "CRITICAL"),
            "Unknown": ("⚪", "UNKNOWN"),
        }
        icon, level = level_map.get(band, ("⚪", "UNKNOWN"))

        why = risk.get("why", [])
        primary = why[0] if why else "Insufficient data"
        secondary = why[1:] if len(why) > 1 else []

        if level in ("HIGH", "CRITICAL"):
            recommendation = "Exercise increased caution. Monitor official marine weather advisories before heading out."
        elif level == "MODERATE":
            recommendation = "Conditions warrant awareness. Check the latest official forecast before departure."
        elif level == "LOW":
            recommendation = "No unusual analytical signal detected. Standard precautions still apply."
        else:
            recommendation = "Insufficient real data to issue a confident recommendation — check official sources."

        return {
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
            "region": region,
            "icon": icon,
            "level": level,
            "score": score,
            "confidence_pct": risk.get("confidence"),
            "primary_cause": primary,
            "secondary_factors": secondary,
            "recommendation": recommendation,
            "label": "ORCA analytical indication",
            "not_official": "This is NOT an official government safety warning. Always check IMD / INCOIS / Coast Guard advisories.",
        }
