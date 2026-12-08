"""Parse Carbetic's CSV export (per developer, 30 Nov 2026).
Columns: date,time,name,method,portion_basis,counted,edited,low_confidence,confidence,
         net_g,total_g,fiber_g,sugar_alcohol_g,fat_g,protein_g,kcal
UTF-8 with BOM, comma-separated, date yyyy-MM-dd, time HH:mm (local), decimal point."""
import csv, io
from datetime import datetime

_NO = {"0", "false", "no", "n", "nein"}


def _num(v):
    v = (v or "").strip().replace(",", ".")
    try:
        return float(v) if v else None
    except ValueError:
        return None


def parse_carbetic_csv(text: str):
    """Returns (meals, skipped). Carbs = net_g (falls back to total_g).
    Rows with counted=false are skipped."""
    text = text.lstrip("﻿")
    meals, skipped = [], 0
    for row in csv.DictReader(io.StringIO(text)):
        row = {(k or "").strip().lower(): v for k, v in row.items()}
        try:
            t = datetime.strptime(f"{row['date'].strip()} {row['time'].strip()}", "%Y-%m-%d %H:%M")
        except (KeyError, ValueError, AttributeError):
            skipped += 1
            continue
        if (row.get("counted") or "").strip().lower() in _NO:
            skipped += 1
            continue
        carbs = _num(row.get("net_g"))
        if carbs is None:
            carbs = _num(row.get("total_g"))
        if carbs is None:
            skipped += 1
            continue
        meals.append({"time": t, "name": (row.get("name") or "").strip() or None, "carbs_g": carbs,
                      "fat_g": _num(row.get("fat_g")), "protein_g": _num(row.get("protein_g"))})
    return meals, skipped
