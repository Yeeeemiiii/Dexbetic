import os, tempfile
from datetime import datetime
from app.carbetic_csv import parse_carbetic_csv

HDR = "date,time,name,method,portion_basis,counted,edited,low_confidence,confidence,net_g,total_g,fiber_g,sugar_alcohol_g,fat_g,protein_g,kcal\n"

def test_parse_with_bom_and_skips():
    csv_text = "﻿" + HDR + (
        "2026-11-29,12:30,Pasta,3d,plate,true,false,false,0.8,62.5,68,5.5,0,12,18,540\n"
        "2026-11-29,19:05,Soup,voice,bowl,false,false,false,0.9,20,22,2,0,3,5,150\n"   # not counted
        "bad-date,19:05,X,3d,plate,true,false,false,0.9,20,22,2,0,3,5,150\n"           # bad date
        "2026-11-30,08:00,Toast,quick,slice,true,false,true,0.5,,15,1,0,,,80\n")       # net empty -> total
    meals, skipped = parse_carbetic_csv(csv_text)
    assert skipped == 2 and len(meals) == 2
    assert meals[0]["time"] == datetime(2026, 11, 29, 12, 30) and meals[0]["carbs_g"] == 62.5
    assert meals[0]["fat_g"] == 12 and meals[0]["protein_g"] == 18
    assert meals[1]["carbs_g"] == 15 and meals[1]["fat_g"] is None

def test_import_dedupes():
    fd, path = tempfile.mkstemp(suffix=".db"); os.close(fd)
    os.environ["DB_PATH"] = path
    import importlib, app.db as db
    importlib.reload(db)
    meals, _ = parse_carbetic_csv(HDR + "2026-11-29,12:30,Pasta,3d,plate,true,false,false,0.8,62.5,68,5,0,12,18,540\n")
    assert db.import_meals(meals) == (1, 0)
    assert db.import_meals(meals) == (0, 1)
    os.remove(path)
