"""Parse a Dexcom Clarity CSV export into glucose readings.

Typical Clarity layout (English): header row with
  Index, Timestamp (YYYY-MM-DDThh:mm:ss), Event Type, Event Subtype, Patient Info, Device Info,
  Source Device ID, Glucose Value (mg/dL), Insulin Value (u), Carb Value (grams), Duration (hh:mm:ss),
  Glucose Rate of Change (mg/dL/min), Transmitter Time (Long Integer), Transmitter ID
The first few data rows are patient metadata with an empty timestamp; glucose rows have Event Type "EGV".
Values can be "Low"/"High" (outside sensor range). Some accounts export mmol/L. Timestamps are local time.
This parser is deliberately tolerant (comma or semicolon, German/English header words) but has only been
tested on synthetic samples, so check the result summary after the first real import.
Insulin and carb rows are ignored on purpose."""
import csv, io
from datetime import datetime

MMOL_TO_MGDL = 18.0182
LOW_MGDL, HIGH_MGDL = 40, 400  # Dexcom G7 reporting range limits


def _find(headers, *needles):
    for i, h in enumerate(headers):
        hl = h.lower()
        if any(n in hl for n in needles):
            return i
    return None


def _parse_time(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def parse_clarity_csv(text: str):
    """Returns (readings, skipped, unit). readings: [{'time': datetime, 'mg_dl': int}]"""
    text = text.lstrip("﻿")
    first = text.splitlines()[0] if text.strip() else ""
    delim = ";" if first.count(";") > first.count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        return [], 0, "mg/dL"
    headers = [h.strip() for h in rows[0]]
    ti = _find(headers, "timestamp", "zeitstempel")
    gi = _find(headers, "glucose value", "glukosewert", "glukose")
    ei = _find(headers, "event type", "ereignistyp")
    if ti is None or gi is None:
        raise ValueError("Not a Clarity CSV: could not find Timestamp and Glucose Value columns")
    unit = "mmol/L" if "mmol" in headers[gi].lower() else "mg/dL"
    readings, skipped = [], 0
    for r in rows[1:]:
        if len(r) <= max(ti, gi):
            continue
        if ei is not None and len(r) > ei and r[ei].strip().upper() not in ("EGV", ""):
            continue  # insulin, carbs, calibration, metadata ...
        t = _parse_time(r[ti])
        g = r[gi].strip()
        if t is None or not g:
            continue  # metadata rows have no timestamp / glucose
        gl = g.lower()
        if gl in ("low", "niedrig"):
            val = LOW_MGDL
        elif gl in ("high", "hoch"):
            val = HIGH_MGDL
        else:
            try:
                x = float(g.replace(",", "."))
            except ValueError:
                skipped += 1
                continue
            val = x * MMOL_TO_MGDL if unit == "mmol/L" else x
        readings.append({"time": t, "mg_dl": int(round(val))})
    return readings, skipped, unit
