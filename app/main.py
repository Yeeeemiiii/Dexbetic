import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from . import db, glucose
from .analysis import post_meal_summary
from .carbetic_csv import parse_carbetic_csv
from .clarity_csv import parse_clarity_csv

app = FastAPI(title="Glucose + Meals dashboard (informational only)")


class MealIn(BaseModel):
    carbs_g: float
    fat_g: Optional[float] = None
    protein_g: Optional[float] = None
    note: Optional[str] = None
    time: Optional[datetime] = None  # default: now


@app.post("/api/meals")
def add_meal(m: MealIn, x_token: Optional[str] = Header(default=None)):
    # If MEAL_TOKEN is set, require it (so nobody else on the network can add meals).
    tok = os.environ.get("MEAL_TOKEN")
    if tok and x_token != tok:
        raise HTTPException(status_code=401, detail="bad token")
    # Target for an iOS Shortcut ("Log meal") after a Carbetic scan.
    db.add_meal(m.time or datetime.now(), m.carbs_g, m.fat_g, m.protein_g, m.note)
    return {"ok": True}


@app.post("/api/import/carbetic")
async def import_carbetic(request: Request, x_token: Optional[str] = Header(default=None)):
    """Body = the raw text of Carbetic's CSV export (no multipart needed)."""
    tok = os.environ.get("MEAL_TOKEN")
    if tok and x_token != tok:
        raise HTTPException(status_code=401, detail="bad token")
    raw = await request.body()
    meals, skipped = parse_carbetic_csv(raw.decode("utf-8-sig", errors="replace"))
    added, dup = db.import_meals(meals)
    return {"added": added, "duplicates": dup, "skipped": skipped}


@app.post("/api/import/clarity")
async def import_clarity(request: Request, x_token: Optional[str] = Header(default=None)):
    """Body = the raw text of a Dexcom Clarity CSV export."""
    tok = os.environ.get("MEAL_TOKEN")
    if tok and x_token != tok:
        raise HTTPException(status_code=401, detail="bad token")
    raw = await request.body()
    try:
        readings, skipped, unit = parse_clarity_csv(raw.decode("utf-8-sig", errors="replace"))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    added, dup = db.import_readings(readings)
    return {"added": added, "duplicates": dup, "skipped": skipped, "unit": unit,
            "first": min((r["time"] for r in readings), default=None),
            "last": max((r["time"] for r in readings), default=None)}


def _iso(rows):
    return [{**r, "time": r["time"].isoformat()} for r in rows]


@app.get("/api/timeline")
def timeline(hours: int = 6):
    end = glucose.window_end()
    start = end - timedelta(hours=hours)
    return {"end": end.isoformat(), "start": start.isoformat(),
            "readings": _iso(glucose.get_readings(hours, end)),
            "meals": _iso(db.meals_between(start, end))}


@app.get("/api/summary")
def summary(hours: int = 24):
    end = glucose.window_end()
    start = end - timedelta(hours=hours)
    res = post_meal_summary(db.meals_between(start, end), glucose.get_readings(hours + 3, end + timedelta(hours=3)))
    return _iso(res)


@app.get("/")
def index():
    return FileResponse("static/index.html")


app.mount("/static", StaticFiles(directory="static"), name="static")
