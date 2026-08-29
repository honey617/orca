"""
ORCA — Oceanic Research & Coastal Analytics
Multi-Agent Marine Intelligence Platform (SIH26176, ISRO)

Run with:  streamlit run app.py

Scientific integrity notice: every number in this app is either (a) fetched
live from a real public data service (NOAA ERDDAP, Copernicus Marine,
Open-Meteo) or (b) a documented, deterministic calculation on top of that
real data. Demo Mode uses fixed, clearly-labelled historical/recorded
values — never presented as live. ORCA is an experimental decision-support
tool, not an official government advisory.
"""
import datetime as dt
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import folium
from streamlit_folium import st_folium

from config import REGIONS
from agents.decision_agent import DecisionAgent
from agents.chat_agent import ChatAgent
from demo.scenarios import DEMO_SCENARIOS, scenario_to_result
from utils.formatting import freshness_str, band_color, band_icon
from utils.i18n import LANGUAGES, t
from utils.noaa_client import fetch_sst_point

st.set_page_config(page_title="ORCA — Marine Intelligence Platform", page_icon="🐋",
                    layout="wide", initial_sidebar_state="expanded")

# ---------------------------------------------------------------------------
# Styling — professional scientific dashboard, not a decorative landing page
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
.stApp { background: #0a1929; }
h1, h2, h3, h4 { color: #e3f2fd !important; font-weight: 600; }
p, li, span, label, .stMarkdown { color: #b0bec5; }
[data-testid="stSidebar"] { background: #071322; border-right: 1px solid #1e3a5f; }
.orca-card {
    background: #0f2438; border: 1px solid #1e3a5f; border-radius: 10px;
    padding: 1rem 1.2rem; margin-bottom: 0.8rem;
}
.orca-hero {
    background: #0f2438; border: 1px solid #1e3a5f; border-radius: 10px;
    padding: 1.2rem 1.6rem; margin-bottom: 1rem;
}
.status-dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; }
.dot-green { background:#06d6a0; } .dot-yellow { background:#ffd166; }
.dot-red { background:#e63946; } .dot-grey { background:#6c757d; }
.risk-badge {
    display:inline-block; padding: 0.3rem 0.9rem; border-radius: 8px;
    font-weight:700; font-size:1.1rem; color:#0a1929;
}
.disclaimer-box {
    background: #1a2f45; border-left: 3px solid #ffd166; border-radius: 4px;
    padding: 0.6rem 1rem; font-size: 0.85rem; color: #cfd8dc; margin: 0.6rem 0;
}
[data-testid="stMetricValue"] { color: #e3f2fd !important; }
.agent-log-line { font-family: monospace; font-size: 0.85rem; padding: 2px 0; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

DISCLAIMER = ("ORCA provides experimental marine intelligence and decision-support indicators "
              "derived from available environmental datasets. It does not replace official "
              "weather, maritime, fisheries or disaster-management advisories.")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🐋 ORCA")
    st.caption("Oceanic Research & Coastal Analytics")
    st.caption("Multi-Agent Marine Intelligence Platform · SIH26176")
    st.divider()

    demo_mode_on = st.toggle("🎬 Demo Mode (historical/recorded data)", value=False)
    if demo_mode_on:
        demo_scenario = st.selectbox("Scenario", list(DEMO_SCENARIOS.keys()))
        st.caption(DEMO_SCENARIOS[demo_scenario]["description"])

    region = st.selectbox("Coastal region", list(REGIONS.keys()), index=1)
    coords = dict(REGIONS[region])
    if region == "Custom":
        coords["lat"] = st.number_input("Latitude", value=coords["lat"], format="%.3f")
        coords["lon"] = st.number_input("Longitude", value=coords["lon"], format="%.3f")

    language = st.selectbox("Language (Simple Mode phrases)", LANGUAGES)

    st.divider()
    st.markdown("**Real data sources:**")
    st.caption("🌡️ NOAA ERDDAP — OISST v2.1 SST")
    st.caption("🌿 Copernicus Marine — chlorophyll-a")
    st.caption("💨 Open-Meteo — wind")
    st.caption("🌊 Open-Meteo Marine — waves")
    st.divider()
    if st.button("🔄 Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ---------------------------------------------------------------------------
# Load result (real pipeline or demo scenario)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def load_real_result(region, lat, lon):
    return DecisionAgent().run(region, lat, lon)


if demo_mode_on:
    result = scenario_to_result(demo_scenario, region, coords["lat"], coords["lon"])
else:
    with st.spinner("Running collaborative agents on real ocean data..."):
        result = load_real_result(region, coords["lat"], coords["lon"])

risk = result["risk"]
insights = result["insights"]
pfz = result["pfz"]
alert = result["alert"]
bundle = result["bundle"]
weather = result["weather_bundle"]

# ---------------------------------------------------------------------------
# Header / Mission banner
# ---------------------------------------------------------------------------
if demo_mode_on:
    st.warning(f"🎬 **DEMO MODE — HISTORICAL/RECORDED DATA** ({demo_scenario}). Not a live feed.", icon="🎬")

hcol1, hcol2 = st.columns([2, 1])
with hcol1:
    st.markdown(f"# 🐋 ORCA — {region}")
    st.caption("Multi-Agent Marine Intelligence Platform")
with hcol2:
    if risk["score"] is not None:
        st.markdown(
            f"<div style='text-align:right; padding-top:0.5rem;'>"
            f"<span class='risk-badge' style='background:{band_color(risk['band'])}'>"
            f"{band_icon(risk['band'])} MARINE RISK: {risk['score']} / 100 — {risk['band'].upper()}</span>"
            f"</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='text-align:right;'><span class='risk-badge' style='background:#6c757d;'>⚪ RISK: UNAVAILABLE</span></div>", unsafe_allow_html=True)

# Data status row
status_parts = []
for label, block in [("NOAA SST", bundle["sst"]), ("Copernicus Chl", bundle["chlorophyll"]),
                      ("Open-Meteo Wind", weather["wind"]), ("Open-Meteo Waves", weather["waves"])]:
    dot = "dot-green" if block.get("ok") else "dot-red"
    fresh = "DEMO" if demo_mode_on else freshness_str(block.get("fetched_at"))
    status_parts.append(f"<span class='status-dot {dot}'></span>{label} <span style='color:#78909c'>({fresh})</span>")
st.markdown(" &nbsp;&nbsp;·&nbsp;&nbsp; ".join(status_parts), unsafe_allow_html=True)
st.markdown(f"<div class='disclaimer-box'>⚠️ {DISCLAIMER}</div>", unsafe_allow_html=True)

tabs = st.tabs(["🏠 Mission Control", "🗺️ Map", "💬 Ask ORCA", "⚖️ Compare Regions", "📄 Report", "🧠 Architecture"])

# ---------------------------------------------------------------------------
# TAB 1 — Mission Control (home)
# ---------------------------------------------------------------------------
with tabs[0]:
    c1, c2, c3, c4, c5 = st.columns(5)
    comps = risk.get("components", {})
    c1.metric("🌡️ Heat Risk", comps.get("heat") if comps.get("heat") is not None else "N/A")
    c2.metric("🌊 Ocean Risk", comps.get("ocean") if comps.get("ocean") is not None else "N/A")
    c3.metric("⛈️ Weather Risk", comps.get("weather") if comps.get("weather") is not None else "N/A")
    c4.metric("🌿 Ecosystem Risk", comps.get("ecosystem") if comps.get("ecosystem") is not None else "N/A")
    c5.metric("🎣 PFZ Suitability", pfz.get("suitability_score") if pfz.get("suitability_score") is not None else "N/A")

    left, right = st.columns([1.3, 1])
    with left:
        st.markdown("#### Why is the risk " + (risk["band"].upper() if risk["score"] is not None else "UNKNOWN") + "?")
        st.markdown("<div class='orca-card'>", unsafe_allow_html=True)
        for w in risk.get("why", []):
            st.write("•", w)
        st.markdown(f"**Confidence:** {risk.get('confidence')}%  ")
        conf = risk.get("confidence") or 0
        st.progress(conf / 100)
        st.caption(f"Data quality: {risk.get('data_quality')} — confidence reflects the fraction of "
                    "risk-index evidence sources that were actually available (documented weights in agents/risk_agent.py).")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("#### 🚨 Alert")
        st.markdown("<div class='orca-card'>", unsafe_allow_html=True)
        st.markdown(f"**{alert['icon']} {alert['level']}** — {alert['primary_cause']}")
        for s in alert.get("secondary_factors", []):
            st.write("•", s)
        st.write(f"**Recommendation:** {alert['recommendation']}")
        st.caption(f"_{alert['label']} — {alert['not_official']}_")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("#### Live readings")
        st.markdown("<div class='orca-card'>", unsafe_allow_html=True)
        st.write(f"🌡️ SST: **{insights.get('sst_latest_c', 'N/A')}°C** "
                 f"(anomaly {insights.get('sst_anomaly_c', 'N/A')}°C)")
        st.write(f"🌿 Chlorophyll-a: **{insights.get('chl_latest', 'N/A')} mg/m³**")
        wind_d = weather["wind"].get("data") or {}
        wave_d = weather["waves"].get("data") or {}
        st.write(f"💨 Wind: **{wind_d.get('wind_speed_kmh', 'N/A')} km/h** {wind_d.get('compass', '')}")
        st.write(f"🌊 Waves: **{wave_d.get('wave_height_m', 'N/A')} m**, period {wave_d.get('wave_period_s', 'N/A')} s")
        st.markdown("</div>", unsafe_allow_html=True)

        m = folium.Map(location=[coords["lat"], coords["lon"]], zoom_start=6, tiles="CartoDB dark_matter")
        folium.CircleMarker(location=[coords["lat"], coords["lon"]], radius=9,
                             color=band_color(risk["band"]), fill=True,
                             fill_color=band_color(risk["band"]), fill_opacity=0.85,
                             popup=f"{region}: {risk['band']}").add_to(m)
        st_folium(m, height=260, width=None, key="home_map")

# ---------------------------------------------------------------------------
# TAB 2 — Map with layers
# ---------------------------------------------------------------------------
with tabs[1]:
    st.markdown("#### 🗺️ Analytical Map")
    layer = st.selectbox("Map Layer", ["SST (real 3×3 grid)", "Marine Risk (point)", "PFZ Suitability (point)",
                                        "Chlorophyll (point)", "Wind & Waves (point)"])

    @st.cache_data(ttl=1800, show_spinner=False)
    def sst_grid(center_lat, center_lon, span=1.0, steps=3):
        """Real SST sampled at a small grid of real OISST points — no fabricated interpolation."""
        pts = []
        half = span / 2
        offsets = [(-half + i * (span / (steps - 1))) for i in range(steps)]
        for dlat in offsets:
            for dlon in offsets:
                la, lo = round(center_lat + dlat, 3), round(center_lon + dlon, 3)
                v = fetch_sst_point(la, lo)
                pts.append({"lat": la, "lon": lo, "sst_c": v})
        return pts

    m2 = folium.Map(location=[coords["lat"], coords["lon"]], zoom_start=6, tiles="CartoDB dark_matter")

    if layer.startswith("SST") and not demo_mode_on:
        with st.spinner("Sampling real OISST grid points from NOAA..."):
            grid = sst_grid(coords["lat"], coords["lon"])
        vals = [p["sst_c"] for p in grid if p["sst_c"] is not None]
        if vals:
            vmin, vmax = min(vals), max(vals)
            for p in grid:
                if p["sst_c"] is None:
                    continue
                frac = 0.5 if vmax == vmin else (p["sst_c"] - vmin) / (vmax - vmin)
                color = f"#{int(255*frac):02x}{int(120*(1-frac)):02x}{int(255*(1-frac)):02x}"
                folium.CircleMarker(location=[p["lat"], p["lon"]], radius=14, color=color,
                                     fill=True, fill_color=color, fill_opacity=0.75,
                                     popup=f"SST: {p['sst_c']:.2f}°C").add_to(m2)
            st.caption(f"Real NOAA OISST point samples — range {vmin:.2f}°C to {vmax:.2f}°C across this grid.")
        else:
            st.warning("Could not retrieve real grid SST data right now.")
    elif layer.startswith("SST") and demo_mode_on:
        st.info("Grid sampling uses live NOAA calls and is disabled in Demo Mode — switch off Demo Mode to see the real grid.")
        folium.CircleMarker(location=[coords["lat"], coords["lon"]], radius=12,
                             color="#00b4d8", fill=True, fill_opacity=0.8).add_to(m2)
    else:
        # single-point layers — honestly labelled as point indicators, not a fabricated spatial field
        if layer.startswith("Marine Risk"):
            color = band_color(risk["band"]) if risk["score"] is not None else "#6c757d"
            popup = f"Risk: {risk.get('score')}/100 ({risk.get('band')})"
        elif layer.startswith("PFZ"):
            score = pfz.get("suitability_score")
            color = "#06d6a0" if (score or 0) >= 60 else ("#ffd166" if (score or 0) >= 30 else "#6c757d")
            popup = f"PFZ Suitability: {score}/100"
        elif layer.startswith("Chlorophyll"):
            color = "#06d6a0"
            popup = f"Chlorophyll-a: {insights.get('chl_latest', 'N/A')} mg/m³"
        else:
            wind_d = weather["wind"].get("data") or {}
            wave_d = weather["waves"].get("data") or {}
            color = "#00b4d8"
            popup = f"Wind: {wind_d.get('wind_speed_kmh', 'N/A')} km/h | Wave: {wave_d.get('wave_height_m', 'N/A')} m"
        folium.CircleMarker(location=[coords["lat"], coords["lon"]], radius=16, color=color,
                             fill=True, fill_color=color, fill_opacity=0.85, popup=popup).add_to(m2)
        st.caption("This layer shows a single-point real-data indicator at the selected region's coordinates "
                    "(a full spatial field for this variable isn't computed in this demo).")

    map_state = st_folium(m2, height=420, width=None, key="analysis_map")

    if map_state and map_state.get("last_clicked"):
        clicked = map_state["last_clicked"]
        st.info(f"📍 Clicked point: {clicked['lat']:.3f}, {clicked['lng']:.3f}")
        if st.button("Analyze this point"):
            with st.spinner("Running agents on the clicked point..."):
                click_result = DecisionAgent().run(f"Custom point ({clicked['lat']:.2f},{clicked['lng']:.2f})",
                                                     clicked["lat"], clicked["lng"])
            st.markdown(f"**Risk at clicked point:** {click_result['risk']['score']} ({click_result['risk']['band']})")
            st.markdown(f"**SST:** {click_result['insights'].get('sst_latest_c', 'N/A')}°C")
            st.markdown(f"**PFZ Suitability:** {click_result['pfz'].get('suitability_score', 'N/A')}")

# ---------------------------------------------------------------------------
# TAB 3 — Chat
# ---------------------------------------------------------------------------
with tabs[2]:
    st.markdown("#### 💬 Ask ORCA")
    mode = st.radio("Chat Mode", ["Auto", "Simple", "Student", "Researcher", "Professional", "Developer"],
                     horizontal=True)
    mode_key = mode.lower()

    if "chat_agent" not in st.session_state:
        st.session_state.chat_agent = ChatAgent()
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content":
            "Hi, I'm **ORCA** 🐋 — ask me about sea temperature, chlorophyll, marine risk, "
            f"or fishing-zone conditions for any Indian coast. Currently focused on **{region}**."}]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    quick_cols = st.columns(3)
    quick_prompts_by_mode = {
        "simple": ["Is the sea safe today?", "Should I go fishing?", "Any warning for today?"],
        "student": ["What is SST anomaly?", "Explain PFZ suitability", "Why does chlorophyll matter?"],
        "researcher": ["Explain the anomaly methodology", "What evidence supports the PFZ signal?",
                        "Show the spatial gradient calculation"],
        "professional": ["Why is the risk high?", "Compare with yesterday", "Recommended action?"],
        "developer": ["Show agent execution log", "Show raw risk output", "Debug this region"],
        "auto": ["Is it safe to go fishing?", "Why is the risk high?", "Explain like I'm a student"],
    }
    prompts = quick_prompts_by_mode.get(mode_key, quick_prompts_by_mode["auto"])
    for c, p in zip(quick_cols, prompts):
        if c.button(p, use_container_width=True, key=f"quick_{p}"):
            st.session_state.messages.append({"role": "user", "content": p})
            with st.spinner("ORCA agents are analyzing real data..."):
                r = st.session_state.chat_agent.respond(p, region, mode=mode_key)
            st.session_state.messages.append({"role": "assistant", "content": r["text"]})
            st.rerun()

    user_input = st.chat_input("e.g. Is there a marine heatwave near Chennai?")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.chat_message("assistant"):
            with st.spinner("ORCA agents are analyzing real data..."):
                r = st.session_state.chat_agent.respond(user_input, region, mode=mode_key)
            st.markdown(r["text"])
        st.session_state.messages.append({"role": "assistant", "content": r["text"]})

# ---------------------------------------------------------------------------
# TAB 4 — Regional comparison
# ---------------------------------------------------------------------------
with tabs[3]:
    st.markdown("#### ⚖️ Compare Coastal Regions")
    st.caption("Uses real data per region (cached 30 min). This can take a moment on first load.")
    chosen = st.multiselect("Regions to compare", [r for r in REGIONS if r != "Custom"],
                             default=["Chennai Coast (Bay of Bengal)", "Mumbai Coast (Arabian Sea)",
                                       "Kochi / Kerala Coast", "Visakhapatnam Coast"])
    if st.button("Run comparison", type="primary"):
        rows = []
        prog = st.progress(0.0)
        for i, rname in enumerate(chosen):
            c = REGIONS[rname]
            with st.spinner(f"Analyzing {rname}..."):
                res = load_real_result(rname, c["lat"], c["lon"])
            rows.append({
                "Region": rname,
                "Risk": res["risk"].get("score"),
                "Band": res["risk"].get("band"),
                "SST (°C)": res["insights"].get("sst_latest_c"),
                "Anomaly (°C)": res["insights"].get("sst_anomaly_c"),
                "Chl (mg/m³)": res["insights"].get("chl_latest"),
                "Wind (km/h)": (res["weather_bundle"]["wind"].get("data") or {}).get("wind_speed_kmh"),
                "Wave (m)": (res["weather_bundle"]["waves"].get("data") or {}).get("wave_height_m"),
                "PFZ": res["pfz"].get("suitability_score"),
            })
            prog.progress((i + 1) / max(len(chosen), 1))
        df = pd.DataFrame(rows)
        st.session_state["compare_df"] = df

    if "compare_df" in st.session_state:
        df = st.session_state["compare_df"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=df["Region"], y=df["Risk"],
                              marker_color=[band_color(b) for b in df["Band"]]))
        fig.update_layout(template="plotly_dark", height=320, title="Marine Risk Index by Region",
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 5 — Report
# ---------------------------------------------------------------------------
with tabs[4]:
    st.markdown("#### 📄 Marine Intelligence Report")
    st.caption("One-click report combining all agent outputs for the currently selected region.")
    report_md = DecisionAgent().build_report_markdown(result)
    st.markdown(report_md)
    st.download_button("⬇️ Download report (Markdown)", data=report_md,
                        file_name=f"ORCA_report_{region.replace(' ', '_')}_{dt.date.today()}.md",
                        mime="text/markdown")

# ---------------------------------------------------------------------------
# TAB 6 — Architecture / Mission Control detail
# ---------------------------------------------------------------------------
with tabs[5]:
    st.markdown("#### 🧠 Agent Mission Control")
    st.markdown(
        """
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
        DecisionAgent
              │
              ▼
          ChatAgent → user
```
        """
    )
    st.markdown("##### Live execution log for this analysis")
    for entry in result["agent_log"]:
        dot = "🟢" if entry["ok"] else "🔴"
        st.markdown(f"<div class='agent-log-line'>{dot} <b>{entry['agent']}</b> — {entry['message']}</div>",
                    unsafe_allow_html=True)

    st.markdown("##### 🔎 Data Provenance")
    prov_col1, prov_col2 = st.columns(2)
    with prov_col1:
        st.json({
            "SST": {"source": bundle["sst"].get("source"), "fetched_at": bundle["sst"].get("fetched_at"),
                     "ok": bundle["sst"].get("ok")},
            "Chlorophyll": {"source": bundle["chlorophyll"].get("source"),
                             "fetched_at": bundle["chlorophyll"].get("fetched_at"),
                             "ok": bundle["chlorophyll"].get("ok")},
        })
    with prov_col2:
        st.json({
            "Wind": {"source": weather["wind"].get("source"), "fetched_at": weather["wind"].get("fetched_at"),
                      "ok": weather["wind"].get("ok")},
            "Waves": {"source": weather["waves"].get("source"), "fetched_at": weather["waves"].get("fetched_at"),
                       "ok": weather["waves"].get("ok")},
        })

    st.markdown("##### ⚙️ Setup for full functionality")
    st.markdown(
        "1. **NOAA SST & Open-Meteo wind/waves** work immediately — no signup.\n"
        "2. **Copernicus chlorophyll** needs a free account: "
        "[data.marine.copernicus.eu](https://data.marine.copernicus.eu), then run `copernicusmarine login` "
        "or set `COPERNICUSMARINE_SERVICE_USERNAME` / `_PASSWORD`.\n"
        "3. **Fluent chat (optional):** set `ANTHROPIC_API_KEY` for LLM-phrased answers — grounded "
        "strictly in real fetched numbers either way."
    )
    st.markdown(f"<div class='disclaimer-box'>⚠️ {DISCLAIMER}</div>", unsafe_allow_html=True)
