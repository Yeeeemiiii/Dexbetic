import os, tempfile, importlib
from datetime import datetime, timedelta
from app.clarity_csv import parse_clarity_csv

HDR = ("Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Event Subtype,Patient Info,Device Info,Source Device ID,"
       "Glucose Value (mg/dL),Insulin Value (u),Carb Value (grams),Duration (hh:mm:ss),"
       "Glucose Rate of Change (mg/dL/min),Transmitter Time (Long Integer),Transmitter ID\n")

def test_parse_clarity():
    t = ("﻿" + HDR +
         "1,,FirstName,,Jane,,,,,,,,,\n"
         "2,,LastName,,Doe,,,,,,,,,\n"
         "10,2026-11-10T13:40:02,EGV,,,,,112,,,,0.5,1,X\n"
         "11,2026-11-10T13:45:02,EGV,,,,,Low,,,,,2,X\n"
         "12,2026-11-10T13:50:02,EGV,,,,,High,,,,,3,X\n"
         "13,2026-11-10T13:55:00,Insulin,Fast-Acting,,,,,4,,,,,\n"
         "14,2026-11-10T13:56:00,Carbs,,,,,,,45,,,,\n"
         "15,2026-11-10T14:00:02,EGV,,,,,abc,,,,,4,X\n")
    rs, skipped, unit = parse_clarity_csv(t)
    assert unit == "mg/dL" and skipped == 1
    assert [r["mg_dl"] for r in rs] == [112, 40, 400]
    assert rs[0]["time"] == datetime(2026, 11, 10, 13, 40, 2)

def test_mmol_and_semicolon():
    t = "Timestamp;Event Type;Glucose Value (mmol/L)\n2026-11-10T13:40:00;EGV;6,7\n"
    rs, _, unit = parse_clarity_csv(t)
    assert unit == "mmol/L" and rs[0]["mg_dl"] == 121

def test_not_clarity():
    try:
        parse_clarity_csv("a,b\n1,2\n"); assert False
    except ValueError:
        pass

def test_store_and_range():
    fd, path = tempfile.mkstemp(suffix=".db"); os.close(fd)
    os.environ["DB_PATH"] = path
    import app.db as db; importlib.reload(db)
    t0 = datetime(2026, 11, 10, 12, 0)
    rs = [{"time": t0 + timedelta(minutes=5 * i), "mg_dl": 100 + i} for i in range(10)]
    assert db.import_readings(rs) == (10, 0)
    assert db.import_readings(rs) == (0, 10)
    assert len(db.readings_between(t0, t0 + timedelta(minutes=20))) == 5
    assert db.latest_reading_time() == t0 + timedelta(minutes=45)
    os.remove(path)
