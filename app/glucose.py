"""Glucose source: stored readings (Clarity import) merged with live Dexcom Share readings (if configured).
DEMO=1 gives fake data. Credentials come from env vars DEXCOM_USER / DEXCOM_PASS (set by the user on their own
machine; never commit them). Dexcom Share must be enabled in the Dexcom G7 app."""
import os, math, random
from datetime import datetime, timedelta
from . import db


def live_configured():
    return bool(os.environ.get("DEXCOM_USER") and os.environ.get("DEXCOM_PASS"))


def window_end():
    """End of the time window to show: now if live/demo, else the newest imported reading (so a
    November CSV opened in December still shows November)."""
    if os.environ.get("DEMO") == "1" or live_configured():
        return datetime.now()
    return db.latest_reading_time() or datetime.now()


def _live(minutes):
    from pydexcom import Dexcom
    d = Dexcom(username=os.environ["DEXCOM_USER"], password=os.environ["DEXCOM_PASS"],
               region=os.environ.get("DEXCOM_REGION", "ous"))
    minutes = min(minutes, 1440)  # Share API: at most 24 h / 288 readings
    rs = d.get_glucose_readings(minutes=minutes, max_count=minutes // 5 + 1)
    return [{"time": r.datetime.replace(tzinfo=None), "mg_dl": r.value, "trend": r.trend_arrow} for r in rs]


def get_readings(hours=6, end=None):
    end = end or window_end()
    start = end - timedelta(hours=hours)
    if os.environ.get("DEMO") == "1":
        rnd = random.Random(1)
        n = min(hours, 72) * 12
        return [{"time": end - timedelta(minutes=5 * i),
                 "mg_dl": int(120 + 40 * math.sin(i / 9) + rnd.randint(-4, 4)), "trend": "→"}
                for i in range(n, -1, -1)]
    merged = {r["time"].replace(second=0, microsecond=0): r for r in db.readings_between(start, end)}
    if live_configured():
        for r in _live(int(hours * 60)):
            merged[r["time"].replace(second=0, microsecond=0)] = r  # live wins (has trend arrow)
    return [merged[k] for k in sorted(merged)]
