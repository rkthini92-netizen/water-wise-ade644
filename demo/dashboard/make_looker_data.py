"""Build Looker Studio-ready CSVs from the Appendix H simulation outputs.

Reads outputs/sim_*.csv and the ERA5 summaries, renames regimes to plain labels,
adds cumulative irrigation and per-year savings, and writes demo/dashboard/looker/*.csv.
Run from anywhere: python demo/dashboard/make_looker_data.py
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_IN = ROOT / "outputs"
OUT = Path(__file__).resolve().parent / "looker"
OUT.mkdir(exist_ok=True)

REGIMES = {
    "fixed": "Fixed design schedule",
    "cf": "Continuous flooding",
    "ww_perfect": "Water Wise (48 h forecast)",
    "ww_same_day": "Water Wise (same-day rain)",
    "ww_noisy": "Water Wise (noisy forecast)",
    "ww_none": "Water Wise (sensor only)",
}
DAILY_REGIMES = ["fixed", "cf", "ww_perfect", "ww_none"]  # keeps the daily file readable
FARM_HA = 2.12
LITRES_PER_MM = FARM_HA * 10_000  # 1 mm on 1 ha = 10,000 L


def read(name):
    with open(OUT_IN / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(name, rows, fields):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def season_label(s):
    return "Main season (Aug-Dec)" if s.startswith("Main") else "Off-season (Feb-Jun)"


# 1. Daily water balance with cumulative irrigation, one row per day per regime
# litres come from the water-usage records so they match Table H7a exactly
litres = {(r["date"], r["regime"]): r["litres"] for r in read("sim_water_usage_records.csv")}
daily = []
cum = defaultdict(float)
for r in read("sim_daily_water_balance.csv"):
    if r["regime"] not in DAILY_REGIMES:
        continue
    key = (r["season"], r["year"], r["regime"])
    irr = float(r["irrigation_mm"])
    cum[key] += irr
    daily.append({
        "date": r["date"],
        "year": r["year"],
        "season": season_label(r["season"]),
        "season_year": f"{season_label(r['season'])} {r['year']}",
        "regime": REGIMES[r["regime"]],
        "day_of_season": r["day"],
        "phase": r["phase"],
        "rain_mm": r["rain_mm"],
        "crop_water_use_mm": r["etc_mm"],
        "irrigation_mm": f"{irr:.2f}",
        "irrigation_litres_2_12ha": f"{float(litres[(r['date'], r['regime'])]):.0f}",
        "cumulative_irrigation_mm": f"{cum[key]:.2f}",
        "water_level_mm": r["level_mm"],
        "bund_overflow_mm": r["spill_mm"],
        "irrigated": 1 if irr > 0 else 0,
        "stress_day": 1 if r["stress"] == "True" else 0,
    })
write("looker_daily_water_balance.csv", daily, list(daily[0]))

# 2. Season totals by year, with saving against continuous flooding
by_year = read("sim_season_results_by_year.csv")
cf = {(r["season"], r["year"]): float(r["irrigation_mm"]) for r in by_year if r["regime"] == "cf"}
rows = []
for r in by_year:
    irr = float(r["irrigation_mm"])
    base = cf[(r["season"], r["year"])]
    rows.append({
        "year": r["year"],
        "season": season_label(r["season"]),
        "regime": REGIMES[r["regime"]],
        "irrigation_mm": f"{irr:.1f}",
        "irrigation_m3_per_ha": f"{irr * 10:.0f}",
        "litres_per_2_12ha_farm": f"{irr * LITRES_PER_MM:.0f}",
        "days_irrigated": r["days_irrigated"],
        "stress_days": r["stress_days"],
        "bund_overflow_mm": r["spill_mm"],
        "season_rain_mm": r["rain_mm"],
        "crop_water_use_mm": r["etc_mm"],
        "saving_vs_continuous_flooding_pct": "" if r["regime"] in ("fixed", "cf") else f"{(1 - irr / base) * 100:.1f}",
    })
write("looker_season_results_by_year.csv", rows, list(rows[0]))

# 3. 10-year season averages (Table H3)
rows = [{
    "season": season_label(r["season"]),
    "regime": REGIMES[r["regime"]],
    "irrigation_mm": r["irrigation_mm"],
    "irrigation_m3_per_ha": r["irrigation_m3_ha"],
    "litres_per_2_12ha_farm": f"{float(r['irrigation_litres_per_2_12ha_farm']):.0f}",
    "days_irrigated": r["days_irrigated"],
    "stress_days": r["stress_days"],
    "bund_overflow_mm": r["spill_mm"],
    "saving_vs_continuous_flooding_pct": "" if r["regime"] in ("fixed", "cf") else r["saving_vs_cf_pct"],
} for r in read("sim_season_summary.csv")]
write("looker_season_summary.csv", rows, list(rows[0]))

# 4. Simulated sensor telemetry, three plots, off-season 2024
rows = [{
    "plot": r["plot_id"],
    "date": r["date"],
    "true_level_mm": r["true_level_mm"],
    "sensor_level_mm": r["sensor_level_mm"],
    "rain_gauge_mm": r["rain_gauge_mm"],
    "irrigation_mm": r["irrigation_mm"],
    "gate_open": 1 if r["valve_open"] == "True" else 0,
    "seepage_mm_day": r["plot_seepage_perc_mm_day"],
} for r in read("sim_sensor_readings.csv")]
write("looker_sensor_readings.csv", rows, list(rows[0]))

# 5. ERA5 monthly climate (Figure 1) and days irrigation not needed (Figure 2)
rows = [{
    "month_no": i + 1,
    "month": r["month"],
    "rainfall_mm": r["rainfall_mm"],
    "crop_water_need_mm": r["paddy_crop_water_need_mm"],
    "rain_minus_need_mm": f"{float(r['rainfall_mm']) - float(r['paddy_crop_water_need_mm']):.0f}",
    "soil_moisture_m3m3": r["soil_moisture_7_28cm_m3m3"],
} for i, r in enumerate(read("muda_monthly_climate_2015_2024.csv"))]
write("looker_monthly_climate.csv", rows, list(rows[0]))

rows = []
for r in read("muda_skip_days_by_year.csv"):
    rows.append({"year": r["year"], "season": "Main season (Aug-Dec)",
                 "pct_days_irrigation_not_needed": r["main_season_aug_dec_pct_days_irrigation_unneeded"]})
    rows.append({"year": r["year"], "season": "Off-season (Feb-Jun)",
                 "pct_days_irrigation_not_needed": r["off_season_feb_jun_pct_days_irrigation_unneeded"]})
write("looker_days_not_needed.csv", rows, list(rows[0]))
