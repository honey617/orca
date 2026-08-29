# 🐋 ORCA — Oceanic Research & Coastal Analytics

**Multi-Agent Marine Intelligence Platform · SIH26176 (ISRO, SIH 2026)**

> Real data → Multiple AI agents → Scientific analysis → Explainable intelligence → Risk assessment → Actionable marine information — understandable to a fisherman, a student, a researcher, and an operational analyst alike.

> **Note on the problem statement:** SIH's official portal currently publishes only the title for SIH26176 ("ORCA — Marine EcOsystem Reasoning with Collaborative Agents"), with no detailed brief released. This build is a defensible, technically credible interpretation of that title — adapt it as ISRO releases more detail.

## What's real, what's calculated, what's demo

Every number in the app falls into exactly one of these buckets, and the UI always tells you which:

1. **Observation** — fetched live from a real public data service.
2. **Analysis** — a documented, deterministic calculation on top of real data (anomaly, trend, spatial gradient, composite risk score).
3. **Interpretation** — what ORCA's heuristics suggest that analysis means (heatwave category, PFZ suitability), always confidence-scored.
4. **Recommendation** — a suggested next step, always paired with "this is not an official advisory."
5. **Demo/Scenario data** — fixed, clearly-labelled historical/recorded snapshots, used only when Demo Mode is explicitly switched on, and never presented as live.

Nothing is silently invented. If a source is down, the app says so and reduces its confidence score rather than guessing.

## Real data sources

| Variable | Source | Auth |
|---|---|---|
| Sea surface temperature | NOAA ERDDAP — OISST v2.1 (satellite-blended) | None — free & public |
| Chlorophyll-a | Copernicus Marine Service — ocean-colour L4 | Free account |
| Wind speed/direction | Open-Meteo Forecast API | None — free & public |
| Wave height/period | Open-Meteo Marine Weather API | None — free & public |
| Spatial SST gradient | NOAA ERDDAP, two real grid points (not a fabricated field) | None |

## Multi-agent architecture

```
 USER QUESTION
      │
      ▼
  ChatAgent
      │
      ├───────────────┐
      ▼               ▼
 DataAgent       WeatherAgent
      │               │
 NOAA / Copernicus  Open-Meteo
      └───────┬───────┘
              ▼
        AnalysisAgent
              │
       ┌──────┼──────┐
       ▼             ▼
   PFZAgent      RiskAgent
       │             │
       └──────┬──────┘
              ▼
         AlertAgent
              │
              ▼
        DecisionAgent  (orchestrator — also logs every step for Mission Control)
              │
              ▼
          ChatAgent → user (in one of 5 response registers)
```

- **DataAgent** — real SST, chlorophyll, and spatial SST gradient (NOAA + Copernicus), disk-cached 30 min.
- **WeatherAgent** — real wind + wave conditions (Open-Meteo), same cache.
- **AnalysisAgent** — SST temporal trend, anomaly vs. real 5-year climatology, marine-heatwave classification.
- **PFZAgent** — "PFZ Suitability Signal" (never called a fishing prediction) from chlorophyll + a genuine **spatial** SST gradient — not a temporal trend mislabeled as a front.
- **RiskAgent** — the unified **Marine Risk Index** (0–100), a documented weighted composite of Heat/Ocean/Weather/Ecosystem sub-scores; weights and thresholds are all in `agents/risk_agent.py`, nothing hidden. Confidence = fraction of weighted evidence actually available.
- **AlertAgent** — turns the risk assessment into a structured alert, always labelled "ORCA analytical indication," never "official warning."
- **DecisionAgent** — orchestrates all of the above, logs every step (powers the live Mission Control view), and builds the downloadable Markdown intelligence report.
- **ChatAgent** — 5 response registers (Simple / Student / Researcher / Professional / Developer) plus Auto-detect, all grounded in the same real DecisionAgent output. Uses Claude for fluent phrasing if `ANTHROPIC_API_KEY` is set; otherwise a fully transparent template responder (works out of the box, zero keys).

## Quick start

```bash
cd orca_marine_ai
pip install -r requirements.txt
streamlit run app.py
```

SST, wind, and waves work immediately — no signup. Chlorophyll and fluent chat are optional (see below).

## Optional setup

**Chlorophyll (Copernicus Marine):**
1. Free account: https://data.marine.copernicus.eu
2. Run once: `copernicusmarine login` (or set `COPERNICUSMARINE_SERVICE_USERNAME` / `_PASSWORD`)

Without this, the app is fully functional — it just reports chlorophyll/PFZ as unavailable and reduces confidence accordingly, rather than guessing.

**Fluent chat (optional):**
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```
Without it, ChatAgent's template responder is used — still fully mode-aware and grounded in real data.

## App tour

- **🏠 Mission Control** — Marine Risk Index, sub-score breakdown, "Why?" explanation, live readings, alert panel.
- **🗺️ Map** — layer selector (real 3×3 NOAA SST grid / risk / PFZ / chlorophyll / wind & wave as point indicators); click anywhere to run the full pipeline on that point.
- **💬 Ask ORCA** — chat with mode selector (Auto/Simple/Student/Researcher/Professional/Developer) and mode-specific quick-prompt buttons.
- **⚖️ Compare Regions** — run the real pipeline across multiple coasts and compare risk/SST/chlorophyll/wind/wave/PFZ side by side.
- **📄 Report** — one-click downloadable Markdown intelligence report (location, risk breakdown, why, PFZ indicators, data provenance, disclaimer).
- **🧠 Architecture** — the agent pipeline diagram, a live execution log for the current analysis, and full data provenance.

## Demo Mode

A sidebar toggle switches to 5 fixed, clearly-labelled scenarios (Normal / Marine Heatwave / High PFZ Signal / Rough Sea / Multi-factor High Risk) built from real, published ranges (e.g. the 2015–2016 Arabian Sea marine heatwave) rather than live queries — useful for a predictable presentation, and the UI always marks it **"DEMO MODE — HISTORICAL/RECORDED DATA."** See `demo/scenarios.py` for sourcing notes on every value.

## Scientific integrity notes

- A **temporal** SST trend (warming over time at one point) is never presented as a **spatial** front — `PFZAgent` uses a genuine spatial gradient from two real OISST grid points instead.
- The Marine Risk Index is explicitly a documented heuristic composite, not a validated scientific model — weights are visible in code and in the Researcher chat mode.
- PFZ output is always called a "Suitability Signal," paired with a confidence score and an explicit "not an official fishing advisory" disclaimer.
- Every alert distinguishes "ORCA analytical indication" from "Official Advisory" (IMD/INCOIS/Coast Guard).

## Project structure

```
orca_marine_ai/
├── app.py                    # Streamlit UI — Mission Control, Map, Chat, Compare, Report, Architecture
├── config.py                 # data endpoints, regions, thresholds, weights
├── agents/
│   ├── data_agent.py         # real SST / chlorophyll / spatial gradient (NOAA + Copernicus)
│   ├── weather_agent.py      # real wind / waves (Open-Meteo)
│   ├── analysis_agent.py     # SST trend, anomaly, heatwave classification
│   ├── pfz_agent.py          # PFZ Suitability Signal (spatial gradient + chlorophyll)
│   ├── risk_agent.py         # Marine Risk Index (documented weighted composite)
│   ├── alert_agent.py        # structured, clearly-labelled alerts
│   ├── decision_agent.py     # orchestrator + Mission Control log + report builder
│   └── chat_agent.py         # 5 response registers + auto-detect, LLM or template
├── demo/scenarios.py         # 5 recorded/historical demo scenarios, clearly labelled
├── utils/
│   ├── noaa_client.py        # NOAA ERDDAP REST client
│   ├── copernicus_client.py  # Copernicus Marine Toolbox wrapper
│   ├── weather_client.py     # Open-Meteo wind + wave client
│   ├── formatting.py         # freshness/band-color helpers
│   └── i18n.py                # hand-written Simple-Mode phrases (EN/Tamil/Telugu/Hindi/Malayalam)
├── data/cache/                # local cache of real API responses (30 min TTL)
└── requirements.txt
```

## Extending this further

- Swap in INCOIS's official PFZ advisory feed if/when it exposes a public API.
- Full grid-based spatial fields (currently point/3×3-grid indicators) if compute budget allows.
- PDF report export (currently Markdown) via a document-generation library.
- Deeper multilingual coverage beyond the current hand-written Simple Mode phrases.
- SMS/WhatsApp push alerts for fisherfolk when risk crosses the High/Critical threshold.
# orca
