"""
PFZAgent
--------
Computes a "PFZ Suitability Signal" — explicitly NOT a fishing prediction
or official advisory. Mirrors the conceptual logic behind INCOIS Potential
Fishing Zone advisories (nutrient-rich upwelling zones, indicated by
elevated chlorophyll co-located with a real spatial SST gradient/front),
but is a simplified, unvalidated heuristic built from two public satellite
variables only.

Important scientific correction from the earlier prototype: a *temporal*
SST trend (warming/cooling over time at one point) is NOT the same as a
*spatial* SST front (temperature difference across space at one time).
Fronts are what concentrate nutrients and fish — so this agent uses the
real spatial gradient computed by DataAgent, not the temporal trend.
"""
from __future__ import annotations

from config import PFZ_CHL_THRESHOLD_MG_M3

SPATIAL_GRADIENT_FRONT_THRESHOLD_C = 0.15  # °C per ~50km — modest but real front


class PFZAgent:
    def assess(self, chl_block: dict, gradient_block: dict) -> dict:
        result = {
            "suitability_score": None,
            "confidence_pct": None,
            "indicators": [],
            "disclaimer": ("This is an analytical indicator based on chlorophyll and sea-surface-"
                           "temperature gradient data. It is NOT an official fishing advisory — "
                           "always follow INCOIS / local fisheries department guidance."),
        }

        chl_ok = chl_block.get("ok") and chl_block.get("data")
        grad_ok = gradient_block.get("ok") and gradient_block.get("data")

        sources_available = sum([bool(chl_ok), bool(grad_ok)])
        if sources_available == 0:
            result["confidence_pct"] = 0
            result["indicators"].append("✗ No real data available to assess PFZ suitability")
            return result

        score = 0
        max_score = 0

        if chl_ok:
            latest_chl = chl_block["data"][-1]["chl_mg_m3"]
            max_score += 60
            if latest_chl >= PFZ_CHL_THRESHOLD_MG_M3:
                score += 60
                result["indicators"].append(f"✓ Elevated chlorophyll ({latest_chl:.2f} mg/m³)")
            else:
                result["indicators"].append(f"✗ Chlorophyll below threshold ({latest_chl:.2f} mg/m³)")

        if grad_ok:
            grad = gradient_block["data"]["gradient_c_per_~50km"]
            max_score += 40
            if grad >= SPATIAL_GRADIENT_FRONT_THRESHOLD_C:
                score += 40
                result["indicators"].append(f"✓ Real spatial SST gradient detected ({grad:.2f}°C/~50km — a possible front)")
            else:
                result["indicators"].append(f"✗ Weak spatial SST gradient ({grad:.2f}°C/~50km)")
        else:
            result["indicators"].append("⚠️ Spatial SST gradient unavailable")

        suitability = round((score / max_score) * 100) if max_score else None
        confidence = round((sources_available / 2) * 100)

        result["suitability_score"] = suitability
        result["confidence_pct"] = confidence
        return result
