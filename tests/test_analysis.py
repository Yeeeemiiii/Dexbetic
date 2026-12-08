from datetime import datetime, timedelta
from app.analysis import post_meal_summary

def test_rise_and_peak():
    t0 = datetime(2026, 11, 26, 12, 0)
    rs = [{"time": t0 + timedelta(minutes=5 * i), "mg_dl": v}
          for i, v in enumerate([100, 110, 130, 160, 170, 150, 130])]
    out = post_meal_summary([{"time": t0, "carbs_g": 50}], rs)[0]
    assert out["start_mg_dl"] == 100 and out["peak_mg_dl"] == 170
    assert out["rise_mg_dl"] == 70 and out["minutes_to_peak"] == 20

def test_not_enough_data():
    t0 = datetime(2026, 11, 26, 12, 0)
    out = post_meal_summary([{"time": t0, "carbs_g": 30}], [])[0]
    assert out["rise_mg_dl"] is None
