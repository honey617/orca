"""
ChatAgent
---------
Conversational front door of ORCA, now with distinct response registers so
the SAME underlying pipeline (DecisionAgent -> real data + agent reasoning)
is understandable to a fisherman, a student, a researcher, an operational
analyst, or a developer debugging the system.

Modes: simple | student | researcher | professional | developer | auto
"Auto" picks a mode heuristically from question complexity/vocabulary and
can always be overridden by the user in the UI.

Two phrasing engines, same underlying facts either way:
  1. LLM mode (ANTHROPIC_API_KEY set) — Claude phrases the answer, but is
     given ONLY the real computed values as context and is explicitly told
     never to invent a figure.
  2. Template mode (always available) — transparent, rule-based, zero keys.
"""
from __future__ import annotations
import re

from config import REGIONS, ANTHROPIC_API_KEY
from agents.decision_agent import DecisionAgent

_REGION_ALIASES = {
    "Mumbai Coast (Arabian Sea)": ["mumbai", "bombay", "arabian sea"],
    "Chennai Coast (Bay of Bengal)": ["chennai", "madras", "bay of bengal"],
    "Kochi / Kerala Coast": ["kochi", "cochin", "kerala"],
    "Visakhapatnam Coast": ["visakhapatnam", "vizag"],
    "Goa Coast": ["goa"],
    "Gujarat / Kutch Coast": ["gujarat", "kutch"],
    "Andaman Sea": ["andaman"],
}

INTENT_KEYWORDS = {
    "temperature": ["temperature", "sst", "warm", "hot", "cold", "heatwave", "heat wave"],
    "chlorophyll": ["chlorophyll", "plankton", "algae", "bloom", "productivity"],
    "fishing": ["fish", "fishing", "pfz", "catch", "trawl"],
    "risk": ["risk", "safe", "safety", "danger", "hazard", "caution"],
    "why": ["why", "explain", "reason", "because"],
    "help": ["help", "what can you do", "commands"],
    "summary": ["summary", "overview", "report", "conditions", "how is", "status"],
}

RESEARCHER_MARKERS = ["methodology", "gradient", "anomaly", "climatology", "confidence interval",
                       "algorithm", "compare", "baseline", "coefficient", "regression", "dataset"]
SIMPLE_MARKERS = ["safe", "go fishing", "should i", "is it ok", "sea today"]


def _detect_intent(text: str) -> str:
    t = text.lower()
    for intent, kws in INTENT_KEYWORDS.items():
        if any(kw in t for kw in kws):
            return intent
    return "summary"


def _detect_region(text: str, default_region: str) -> str:
    t = text.lower()
    for name, aliases in _REGION_ALIASES.items():
        if any(alias in t for alias in aliases):
            return name
    return default_region


def _auto_mode(text: str) -> str:
    t = text.lower()
    if any(m in t for m in RESEARCHER_MARKERS):
        return "researcher"
    if any(m in t for m in SIMPLE_MARKERS):
        return "simple"
    if len(t.split()) <= 6:
        return "simple"
    return "professional"


class ChatAgent:
    def __init__(self):
        self._anthropic_client = None
        if ANTHROPIC_API_KEY:
            try:
                import anthropic
                self._anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            except Exception:
                self._anthropic_client = None
        self._decision_agent = DecisionAgent()

    def respond(self, user_message: str, current_region: str, mode: str = "auto") -> dict:
        region = _detect_region(user_message, current_region)
        coords = REGIONS[region]
        intent = _detect_intent(user_message)
        effective_mode = _auto_mode(user_message) if mode == "auto" else mode

        result = self._decision_agent.run(region, coords["lat"], coords["lon"])

        if self._anthropic_client and effective_mode != "developer":
            text = self._respond_with_llm(user_message, result, effective_mode)
        else:
            text = self._respond_with_template(result, intent, effective_mode)

        return {"text": text, "region_used": region, "mode_used": effective_mode, "result": result}

    # -- LLM phrasing, grounded strictly in DecisionAgent's real output ----
    def _respond_with_llm(self, user_message, result, mode) -> str:
        risk, insights, pfz, alert = result["risk"], result["insights"], result["pfz"], result["alert"]
        context = (
            f"Region: {result['region']}\n"
            f"Marine Risk Index: {risk.get('score')}/100 ({risk.get('band')}), confidence {risk.get('confidence')}%\n"
            f"Risk components: {risk.get('components')}\n"
            f"Why: {risk.get('why')}\n"
            f"SST: {insights.get('sst_latest_c')}°C, anomaly {insights.get('sst_anomaly_c')}°C, "
            f"category: {insights.get('mhw_category')}\n"
            f"Chlorophyll: {insights.get('chl_latest')} mg/m3\n"
            f"PFZ suitability: {pfz.get('suitability_score')} (confidence {pfz.get('confidence_pct')}%), "
            f"indicators: {pfz.get('indicators')}\n"
            f"Alert level: {alert.get('level')}, recommendation: {alert.get('recommendation')}\n"
        )
        mode_instructions = {
            "simple": "Audience: a fisherman or coastal resident with no technical background. Use short, "
                      "plain sentences, no jargon, no raw formulas. Focus on practical caution.",
            "student": "Audience: a school/college student learning oceanography. Explain concepts simply, "
                       "define any term you use, and briefly say why it matters.",
            "researcher": "Audience: an oceanographer/researcher. Be precise and technical, cite the exact "
                          "numbers, mention data sources, methodology, and confidence/uncertainty explicitly.",
            "professional": "Audience: a government/operational analyst. Be concise and decision-oriented: "
                             "risk level, key drivers ranked, trend, and a recommended action.",
        }
        system = (
            "You are ORCA, an explainable marine-intelligence assistant for coastal India. "
            "Use ONLY the numbers given in the context — never invent or estimate a figure not provided. "
            "If data is marked unavailable, say so plainly. Always make clear this is an analytical "
            "indicator, not an official government advisory, when discussing risk or fishing conditions. "
            f"{mode_instructions.get(mode, mode_instructions['professional'])} "
            "Keep the answer to 4-8 sentences unless the question asks for more detail."
        )
        try:
            msg = self._anthropic_client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=500,
                system=system,
                messages=[{"role": "user", "content": f"Context:\n{context}\n\nUser question: {user_message}"}],
            )
            return "".join(b.text for b in msg.content if hasattr(b, "text"))
        except Exception as e:
            return self._respond_with_template(result, "summary", mode) + \
                f"\n\n_(Note: Claude API call failed, showed template answer instead — {e})_"

    # -- Template phrasing, one function per mode, zero API keys needed ----
    def _respond_with_template(self, result, intent, mode) -> str:
        if mode == "simple":
            return self._template_simple(result, intent)
        if mode == "student":
            return self._template_student(result, intent)
        if mode == "researcher":
            return self._template_researcher(result, intent)
        if mode == "developer":
            return self._template_developer(result)
        return self._template_professional(result, intent)

    def _template_simple(self, result, intent) -> str:
        risk, alert = result["risk"], result["alert"]
        region = result["region"]
        if risk["score"] is None:
            return f"I couldn't check real conditions for **{region}** right now — please check the latest official marine forecast before heading out."

        band = risk["band"]
        emoji = {"Very Low": "🟢", "Low": "🟢", "Moderate": "🟡", "High": "🟠", "Critical": "🔴"}.get(band, "⚪")
        lines = [f"{emoji} **{region}** — "]
        if band in ("High", "Critical"):
            lines[0] += "conditions need caution today."
        elif band == "Moderate":
            lines[0] += "conditions are okay but worth a check."
        else:
            lines[0] += "conditions look normal today."

        insights = result["insights"]
        wave = (result["weather_bundle"]["waves"].get("data") or {}).get("wave_height_m")
        wind = (result["weather_bundle"]["wind"].get("data") or {}).get("wind_speed_kmh")
        if wave:
            lines.append(f"Waves are around {wave:.1f} metres.")
        if wind:
            lines.append(f"Wind speed is about {wind:.0f} km/h.")
        if insights.get("sst_anomaly_c") is not None and abs(insights["sst_anomaly_c"]) >= 1.0:
            lines.append(f"The sea is running warmer than usual ({insights['sst_anomaly_c']:+.1f}°C).")

        lines.append("\nIf you're going to sea, please check the latest official marine warning before leaving.")
        return "\n".join(lines)

    def _template_student(self, result, intent) -> str:
        insights, risk = result["insights"], result["risk"]
        region = result["region"]
        lines = [f"**Learning about {region}** 🎓\n"]
        if intent == "temperature" or insights.get("sst_anomaly_c") is not None:
            lines.append(
                f"**SST anomaly** means how much warmer or cooler the ocean is compared to what's "
                f"normally expected for this time of year (the 'climatology').\n"
                f"Today's anomaly here: **{insights.get('sst_anomaly_c')}°C** "
                f"(current: {insights.get('sst_latest_c')}°C vs. usual: {insights.get('sst_climatology_c')}°C)."
            )
            lines.append(
                "\nWhy it matters: when the ocean is unusually warm for a sustained period, "
                "it's called a **marine heatwave** — this can stress coral reefs and change where "
                "fish and other marine life live."
            )
        if result["pfz"].get("suitability_score") is not None:
            lines.append(
                f"\n**PFZ Suitability Signal**: {result['pfz']['suitability_score']}/100. "
                "This combines chlorophyll (a proxy for plankton, the base of the marine food chain) "
                "with a *spatial* SST gradient (a temperature 'edge' in the water, called a front) — "
                "fronts often concentrate nutrients that attract fish."
            )
        lines.append(f"\n**Marine Risk Index**: {risk.get('score')}/100 ({risk.get('band')}) — "
                      "a composite score combining heat, sea-state, wind, and ecosystem signals.")
        return "\n".join(lines)

    def _template_researcher(self, result, intent) -> str:
        insights, risk, pfz = result["insights"], result["risk"], result["pfz"]
        bundle, weather = result["bundle"], result["weather_bundle"]
        grad = (bundle["spatial_gradient"].get("data") or {})
        lines = [f"**Technical assessment — {result['region']}**\n"]
        lines.append(f"- SST: {insights.get('sst_latest_c')}°C | Baseline (5yr climatology): {insights.get('sst_climatology_c')}°C "
                      f"| Anomaly: {insights.get('sst_anomaly_c')}°C")
        lines.append(f"- Temporal SST trend: {insights.get('sst_trend_c_per_day')}°C/day")
        if grad:
            lines.append(f"- Spatial SST gradient: {grad.get('gradient_c_per_~50km')}°C per ~50km "
                          f"(method: {grad.get('method')})")
        lines.append(f"- Chlorophyll-a: {insights.get('chl_latest')} mg/m³ "
                      f"(source: {bundle['chlorophyll'].get('source')})")
        wind_d = weather["wind"].get("data") or {}
        wave_d = weather["waves"].get("data") or {}
        lines.append(f"- Wind: {wind_d.get('wind_speed_kmh')} km/h @ {wind_d.get('wind_direction_deg')}°")
        lines.append(f"- Waves: {wave_d.get('wave_height_m')} m, period {wave_d.get('wave_period_s')} s")
        lines.append(f"\n**Marine Risk Index**: {risk.get('score')}/100, confidence {risk.get('confidence')}% "
                      f"(data quality: {risk.get('data_quality')})")
        lines.append(f"Weights used: {risk.get('weights_used')}")
        lines.append(f"Components: {risk.get('components')}")
        lines.append(f"\n**PFZ Suitability**: {pfz.get('suitability_score')}/100, confidence {pfz.get('confidence_pct')}%")
        for ind in pfz.get("indicators", []):
            lines.append(f"  - {ind}")
        lines.append(f"\n_{pfz.get('disclaimer')}_")
        lines.append(f"\nSST source: {bundle['sst'].get('source')}, fetched {bundle['sst'].get('fetched_at')}")
        return "\n".join(lines)

    def _template_professional(self, result, intent) -> str:
        risk, alert = result["risk"], result["alert"]
        lines = [f"**OPERATIONAL ASSESSMENT — {result['region']}**\n"]
        lines.append(f"Risk: **{risk.get('band', 'Unknown').upper()}** ({risk.get('score')}/100)")
        lines.append(f"Confidence: {risk.get('confidence')}% | Data quality: {risk.get('data_quality')}")
        lines.append("\n**Drivers:**")
        for i, w in enumerate(risk.get("why", []), 1):
            lines.append(f"{i}. {w}")
        lines.append(f"\n**Recommended action:** {alert.get('recommendation')}")
        lines.append(f"\n_{alert.get('label')} — {alert.get('not_official')}_")
        return "\n".join(lines)

    def _template_developer(self, result) -> str:
        lines = ["**🧪 System Debug View**\n", "```"]
        for entry in result["agent_log"]:
            status = "OK " if entry["ok"] else "ERR"
            lines.append(f"[{status}] {entry['agent']:14s} {entry['message']}")
        lines.append("```")
        lines.append(f"\nGenerated at: {result['generated_at']}")
        lines.append(f"Risk raw: `{result['risk']}`")
        lines.append(f"PFZ raw: `{result['pfz']}`")
        return "\n".join(lines)
