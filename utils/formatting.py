"""Small formatting helpers shared across the Streamlit UI."""
from __future__ import annotations
import datetime as dt

BAND_COLOR = {
    "Very Low": "#06d6a0", "Low": "#06d6a0", "Moderate": "#ffd166",
    "High": "#f77f00", "Critical": "#e63946", "Unknown": "#6c757d",
}
BAND_ICON = {
    "Very Low": "🟢", "Low": "🟢", "Moderate": "🟡", "High": "🟠",
    "Critical": "🔴", "Unknown": "⚪",
}


def freshness_str(iso_timestamp: str | None) -> str:
    """'Updated X minutes ago' from an ISO8601 UTC timestamp string."""
    if not iso_timestamp:
        return "Unknown"
    try:
        ts = dt.datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
        now = dt.datetime.now(dt.timezone.utc)
        delta = now - ts
        secs = delta.total_seconds()
        if secs < 60:
            return "Just now"
        if secs < 3600:
            return f"Updated {int(secs // 60)} min ago"
        if secs < 86400:
            return f"Updated {int(secs // 3600)} hr ago"
        return f"Updated {int(secs // 86400)} d ago"
    except Exception:
        return "Unknown"


def band_color(band: str) -> str:
    return BAND_COLOR.get(band, "#6c757d")


def band_icon(band: str) -> str:
    return BAND_ICON.get(band, "⚪")
