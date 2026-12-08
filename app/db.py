import sqlite3, os
from datetime import datetime

DB = os.environ.get("DB_PATH", "data.db")


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS meals(
        id INTEGER PRIMARY KEY, time TEXT NOT NULL, carbs_g REAL NOT NULL,
        fat_g REAL, protein_g REAL, note TEXT)""")
    c.execute("CREATE TABLE IF NOT EXISTS readings(time TEXT PRIMARY KEY, mg_dl INTEGER NOT NULL)")
    cols = [r["name"] for r in c.execute("PRAGMA table_info(meals)")]
    if "name" not in cols:  # migrate older databases
        c.execute("ALTER TABLE meals ADD COLUMN name TEXT")
    return c


def add_meal(time: datetime, carbs_g, fat_g=None, protein_g=None, note=None, name=None):
    with conn() as c:
        c.execute("INSERT INTO meals(time,carbs_g,fat_g,protein_g,note,name) VALUES(?,?,?,?,?,?)",
                  (time.isoformat(), carbs_g, fat_g, protein_g, note, name))


def import_meals(meals):
    """Insert meals, skipping ones already stored (same time + name + carbs). Returns (added, duplicates)."""
    added = dup = 0
    with conn() as c:
        for m in meals:
            t = m["time"].isoformat()
            exists = c.execute(
                "SELECT 1 FROM meals WHERE time=? AND COALESCE(name,'')=? AND carbs_g=?",
                (t, m.get("name") or "", m["carbs_g"])).fetchone()
            if exists:
                dup += 1
                continue
            c.execute("INSERT INTO meals(time,carbs_g,fat_g,protein_g,note,name) VALUES(?,?,?,?,?,?)",
                      (t, m["carbs_g"], m.get("fat_g"), m.get("protein_g"), None, m.get("name")))
            added += 1
    return added, dup


def meals_since(since: datetime):
    with conn() as c:
        rows = c.execute("SELECT * FROM meals WHERE time>=? ORDER BY time", (since.isoformat(),)).fetchall()
    return [{"time": datetime.fromisoformat(r["time"]), "carbs_g": r["carbs_g"], "fat_g": r["fat_g"],
             "protein_g": r["protein_g"], "note": r["note"], "name": r["name"]} for r in rows]


def import_readings(readings):
    """Store glucose readings (INSERT OR IGNORE on exact time). Returns (added, duplicates)."""
    added = 0
    with conn() as c:
        for r in readings:
            cur = c.execute("INSERT OR IGNORE INTO readings(time,mg_dl) VALUES(?,?)",
                            (r["time"].isoformat(), r["mg_dl"]))
            added += cur.rowcount
    return added, len(readings) - added


def readings_between(start: datetime, end: datetime):
    with conn() as c:
        rows = c.execute("SELECT time,mg_dl FROM readings WHERE time>=? AND time<=? ORDER BY time",
                         (start.isoformat(), end.isoformat())).fetchall()
    return [{"time": datetime.fromisoformat(r["time"]), "mg_dl": r["mg_dl"], "trend": ""} for r in rows]


def latest_reading_time():
    with conn() as c:
        r = c.execute("SELECT MAX(time) AS t FROM readings").fetchone()
    return datetime.fromisoformat(r["t"]) if r and r["t"] else None


def meals_between(start: datetime, end: datetime):
    return [m for m in meals_since(start) if m["time"] <= end]
