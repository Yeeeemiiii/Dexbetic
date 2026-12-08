"""Pure logic (no web/network deps): post-meal glucose summary.
Informational only. No dosing, no recommendations."""
from datetime import datetime, timedelta


def post_meal_summary(meals, readings, window_min=180):
    """meals: [{'time': datetime, 'carbs_g': float, ...}]
    readings: [{'time': datetime, 'mg_dl': int}] (any order)
    For each meal: glucose at meal time, peak within window, rise, minutes to peak."""
    readings = sorted(readings, key=lambda r: r["time"])
    out = []
    for m in sorted(meals, key=lambda m: m["time"]):
        t0 = m["time"]
        before = [r for r in readings if t0 - timedelta(minutes=15) <= r["time"] <= t0 + timedelta(minutes=5)]
        after = [r for r in readings if t0 <= r["time"] <= t0 + timedelta(minutes=window_min)]
        if not before or not after:
            out.append({**m, "start_mg_dl": None, "peak_mg_dl": None, "rise_mg_dl": None,
                        "minutes_to_peak": None, "note": "not enough readings"})
            continue
        start = min(before, key=lambda r: abs((r["time"] - t0).total_seconds()))
        peak = max(after, key=lambda r: r["mg_dl"])
        out.append({**m, "start_mg_dl": start["mg_dl"], "peak_mg_dl": peak["mg_dl"],
                    "rise_mg_dl": peak["mg_dl"] - start["mg_dl"],
                    "minutes_to_peak": int((peak["time"] - t0).total_seconds() // 60), "note": ""})
    return out
