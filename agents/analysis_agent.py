"""
AnalysisAgent
-------------
Takes the real data fetched by DataAgent and reasons over it: SST trend
(temporal), anomaly vs. real climatology, and marine heatwave
classification. Chlorophyll is summarized here for display, but the PFZ
suitability calculation itself now lives in PFZAgent (which correctly uses
a real *spatial* SST gradient rather than a temporal trend — see that
module's docstring for why the distinction matters).

Every number this agent produces is a deterministic calculation on top of
the real fetched values — nothing here is invented or randomly generated.
"""
from __future__ import annotations
import pandas as pd

from config import MHW_MODERATE_THRESHOLD, MHW_STRONG_THRESHOLD


class AnalysisAgent:
    def analyze(self, bundle: dict) -> dict:
        """bundle: the dict returned by DataAgent.get_all()"""
        insights = {
            "warnings": [], "summary": [],
            "sst_trend_c_per_day": None, "sst_anomaly_c": None,
            "sst_latest_c": None, "sst_climatology_c": None,
            "mhw_category": None, "chl_latest": None,
        }

        sst_block = bundle.get("sst", {})
        chl_block = bundle.get("chlorophyll", {})

        # --- SST temporal trend + anomaly vs real climatology -------------
        if sst_block.get("ok") and sst_block.get("data"):
            df = pd.DataFrame(sst_block["data"])
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")
            if len(df) >= 2:
                span_days = (df["date"].iloc[-1] - df["date"].iloc[0]).days or 1
                trend = (df["sst_c"].iloc[-1] - df["sst_c"].iloc[0]) / span_days
                insights["sst_trend_c_per_day"] = round(float(trend), 4)

            latest_sst = float(df["sst_c"].iloc[-1])
            insights["sst_latest_c"] = round(latest_sst, 2)
            clim = sst_block.get("climatology_c")
            insights["sst_climatology_c"] = round(clim, 2) if clim is not None else None
            if clim is not None:
                anomaly = latest_sst - clim
                insights["sst_anomaly_c"] = round(anomaly, 2)
                if anomaly >= MHW_STRONG_THRESHOLD:
                    insights["mhw_category"] = "Strong marine heatwave signal"
                    insights["warnings"].append(
                        f"SST is {anomaly:.1f}°C above the 5-year climatology — "
                        "consistent with a strong marine heatwave. This can stress "
                        "coral reefs and shift fish distributions."
                    )
                elif anomaly >= MHW_MODERATE_THRESHOLD:
                    insights["mhw_category"] = "Moderate marine heatwave signal"
                    insights["warnings"].append(
                        f"SST is {anomaly:.1f}°C above the climatological average — "
                        "a moderate marine heatwave signal worth monitoring."
                    )
                else:
                    insights["mhw_category"] = "Within normal range"

            insights["summary"].append(
                f"Latest sea surface temperature: {latest_sst:.2f}°C "
                f"(source: {sst_block.get('source')})"
            )
        elif sst_block.get("error"):
            insights["summary"].append(f"SST unavailable: {sst_block['error']}")

        # --- Chlorophyll summary (PFZ scoring itself is PFZAgent's job) ---
        if chl_block.get("ok") and chl_block.get("data"):
            cdf = pd.DataFrame(chl_block["data"])
            latest_chl = float(cdf["chl_mg_m3"].iloc[-1])
            insights["chl_latest"] = round(latest_chl, 2)
            insights["summary"].append(
                f"Latest chlorophyll-a concentration: {latest_chl:.2f} mg/m³ "
                f"(source: {chl_block.get('source')})"
            )
        elif chl_block.get("error"):
            insights["summary"].append(f"Chlorophyll unavailable: {chl_block['error']}")

        return insights
