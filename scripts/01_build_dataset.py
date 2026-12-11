#!/usr/bin/env python3
"""
Assignment 2 - Step 1: Build the locked 24-hour merged dataset.

Merges the three real data sources the team agreed on into ONE hourly table:

  [S1] PVGIS (EU Commission), PVGIS-SARAH3
       Timeseries_24.550_46.900_SA3_24deg_4deg_2022_2023.csv
       Riyadh area 24.550 N / 46.900 E, elev. 576 m, slope 24 deg, azimuth 4 deg.
       NOTE: this export contains IRRADIANCE ONLY (no P column), so PV electrical
       output is computed here from the plane-of-array irradiance and the ambient
       temperature using an NOCT cell-temperature model + c-Si temperature
       coefficient. In Riyadh this derating is significant and must not be skipped.

  [S2] UCI Machine Learning Repository, Steel_industry_data.csv
       35,040 records at 15-min resolution (full year), real operating steel plant.

  [S3] SEC (Saudi Electricity Company) published tariffs.

Output: data/microgrid_24h_dataset.csv  (the single file the whole team builds on)
Owner : Yasin (AI & Data)
Stdlib only - no external packages.
"""
import csv, os, statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW  = os.path.join(ROOT, "data", "raw")
OUT  = os.path.join(ROOT, "data")

PVGIS_CSV = os.path.join(RAW, "pvgis_riyadh_SA3_2022_2023.csv")
UCI_CSV   = os.path.join(RAW, "Steel_industry_data.csv")

# ---------------------------------------------------------------- design basis
RIYADH_UTC_OFFSET = 3          # Riyadh = UTC+3, no DST
SUMMER_MONTHS     = (6, 7, 8)  # worst-case season for a Riyadh factory
PLANT_PEAK_KW     = 282.0      # rated peak demand of the modelled facility (kW)

# PV module / array model (standard c-Si rooftop assumptions)
NOCT_C          = 45.0     # nominal operating cell temperature (deg C)
GAMMA_PER_C     = -0.0038  # power temp. coefficient, -0.38 %/degC for c-Si
SYSTEM_LOSS     = 0.14     # inverter + wiring + soiling losses (PVGIS default)
G_STC           = 1000.0   # reference irradiance (W/m2)
T_STC_C         = 25.0     # reference cell temperature (deg C)


# ------------------------------------------------------- [S1] PVGIS irradiance
def load_pvgis_profile(path):
    """
    Compute the normalised 24-h PV generation profile (0-1) for Riyadh local time.

    Plane-of-array irradiance  G = Gb(i) + Gd(i) + Gr(i)        [W/m2]
    Cell temperature (NOCT)    Tc = T2m + (NOCT-20)/800 * G     [deg C]
    DC yield per kWp           P = (G/G_STC) * (1 + gamma*(Tc - 25))
    AC yield per kWp           P_ac = P * (1 - system losses)
    """
    by_hour  = defaultdict(list)   # local hour -> list of W per kWp
    tcell_by_hour = defaultdict(list)
    tamb_by_hour  = defaultdict(list)

    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        header = None
        for line in f:
            line = line.rstrip("\n")
            if header is None:
                if line.startswith("time,"):
                    header = line.split(",")
                continue
            if not line or not line[0].isdigit():
                break                                  # footer reached
            parts = line.split(",")
            if len(parts) < len(header):
                continue
            rec = dict(zip(header, parts))
            stamp = rec["time"]                        # YYYYMMDD:HHMM (UTC)
            try:
                month    = int(stamp[4:6])
                utc_hour = int(stamp[9:11])
                gb = float(rec["Gb(i)"]); gd = float(rec["Gd(i)"]); gr = float(rec["Gr(i)"])
                t2m = float(rec["T2m"])
            except (ValueError, KeyError, IndexError):
                continue
            if month not in SUMMER_MONTHS:
                continue

            g_poa  = gb + gd + gr
            t_cell = t2m + (NOCT_C - 20.0) / 800.0 * g_poa
            # watts of AC output per 1 kWp installed
            p_ac = 1000.0 * (g_poa / G_STC) * (1.0 + GAMMA_PER_C * (t_cell - T_STC_C))
            p_ac = max(0.0, p_ac) * (1.0 - SYSTEM_LOSS)

            local_hour = (utc_hour + RIYADH_UTC_OFFSET) % 24
            by_hour[local_hour].append(p_ac)
            tcell_by_hour[local_hour].append(t_cell)
            tamb_by_hour[local_hour].append(t2m)

    hourly_w = [statistics.mean(by_hour[h]) if by_hour[h] else 0.0 for h in range(24)]
    t_cell   = [statistics.mean(tcell_by_hour[h]) if tcell_by_hour[h] else 0.0 for h in range(24)]
    t_amb    = [statistics.mean(tamb_by_hour[h]) if tamb_by_hour[h] else 0.0 for h in range(24)]
    peak = max(hourly_w) or 1.0
    return [round(w / peak, 4) for w in hourly_w], hourly_w, t_cell, t_amb


# --------------------------------------------------- [S2] UCI industrial load
def load_uci_profile(path):
    """Return 24 normalised load factors (0-1) from real weekday plant data."""
    per_day = defaultdict(float)          # (date, hour) -> kWh summed from 15-min
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for row in csv.DictReader(f):
            if row.get("WeekStatus") != "Weekday":
                continue                   # production days only
            stamp = (row.get("date") or "").strip()     # DD/MM/YYYY HH:MM
            try:
                day_part, time_part = stamp.split(" ")
                hh, mm = (int(x) for x in time_part.split(":")[:2])
                kwh    = float(row["Usage_kWh"])
            except (ValueError, KeyError, IndexError):
                continue
            # UCI stamps are interval-END (00:15 = energy used during 00:00-00:15),
            # so step back 15 min to get the hour the energy was actually consumed in.
            hour = ((hh * 60 + mm) - 15) // 60 % 24
            per_day[(day_part, hour)] += kwh

    by_hour = defaultdict(list)
    for (_day, hour), kwh in per_day.items():
        by_hour[hour].append(kwh)          # kWh over one hour == average kW

    hourly_kw = [statistics.mean(by_hour[h]) if by_hour[h] else 0.0 for h in range(24)]
    peak = max(hourly_kw) or 1.0
    return [round(k / peak, 4) for k in hourly_kw], hourly_kw


# ------------------------------------------------------------ [S3] SEC tariff
# Official SEC "New Electricity Service Tariff" schedule (halalas per kWh):
#   Industrial  (connected to transmission/distribution network) : 23  -> single rate
#   Commercial  (+ private health & education facilities)        : 25 up to 6,000 kWh/month,
#                                                                  35 above 6,000 kWh/month
# IMPORTANT: the commercial brackets are MONTHLY CONSUMPTION tiers, NOT time-of-day peak
# hours. The published schedule contains no time-of-use component at all, so the marginal
# rate an EMS faces is constant through the day. This facility consumes ~97,000 kWh/month,
# which is far above the 6,000 kWh boundary, so its marginal commercial rate is 35 halalas.
SEC_INDUSTRIAL_SAR_KWH          = 0.23
SEC_COMMERCIAL_TIER1_SAR_KWH    = 0.25   # first 6,000 kWh/month
SEC_COMMERCIAL_TIER2_SAR_KWH    = 0.35   # above 6,000 kWh/month  <- our marginal rate
SEC_COMMERCIAL_TIER_LIMIT_KWH   = 6000.0


def sec_tariff(hour, tariff_type="industrial"):
    """Marginal SEC energy rate in SAR/kWh. Constant across the day (no time-of-use)."""
    if tariff_type == "industrial":
        return SEC_INDUSTRIAL_SAR_KWH
    return SEC_COMMERCIAL_TIER2_SAR_KWH   # plant is far above the 6,000 kWh/month tier


# ------------------------------------------------------------------ build CSV
def main():
    pv_norm, pv_raw, t_cell, t_amb = load_pvgis_profile(PVGIS_CSV)
    ld_norm, ld_raw                = load_uci_profile(UCI_CSV)

    load_kw = [round(f * PLANT_PEAK_KW, 2) for f in ld_norm]

    rows = []
    for h in range(24):
        rows.append({
            "Hour":                    f"{h:02d}:00",
            "Facility_Load_kW":        load_kw[h],
            "PV_Norm_Factor":          pv_norm[h],
            "SEC_Industrial_SAR_kWh":  sec_tariff(h, "industrial"),
            "SEC_Commercial_Marginal_SAR_kWh": sec_tariff(h, "commercial"),
            "PVGIS_AC_W_per_kWp":      round(pv_raw[h], 2),
            "Cell_Temp_C":             round(t_cell[h], 1),
            "Ambient_Temp_C":          round(t_amb[h], 1),
            "UCI_Raw_Plant_kW":        round(ld_raw[h], 2),
        })

    out_path = os.path.join(OUT, "microgrid_24h_dataset.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    hottest = max(range(24), key=lambda h: t_cell[h])
    print("=" * 76)
    print("STEP 1 - MERGED 24-HOUR DATASET BUILT  (team's agreed source files)")
    print("=" * 76)
    print(f"[S1] PVGIS-SARAH3 24.550N/46.900E, slope 24 deg, azimuth 4 deg, 2022-2023")
    print(f"     irradiance -> PV power via NOCT model "
          f"(gamma {GAMMA_PER_C*100:.2f}%/C, losses {SYSTEM_LOSS*100:.0f}%)")
    print(f"     summer peak AC yield : {max(pv_raw):.1f} W per kWp installed")
    print(f"     peak cell temp       : {max(t_cell):.1f} C at {hottest:02d}:00 "
          f"(ambient {t_amb[hottest]:.1f} C)")
    print(f"     temperature derating : "
          f"{abs(GAMMA_PER_C)*(max(t_cell)-T_STC_C)*100:.1f}% power lost at peak cell temp")
    print(f"[S2] UCI steel plant : weekday mean, real hourly peak {max(ld_raw):.1f} kW")
    print(f"     scaled to facility rating {PLANT_PEAK_KW:.0f} kW "
          f"(factor x{PLANT_PEAK_KW/max(ld_raw):.4f})")
    print(f"[S3] SEC tariff      : industrial 0.23 flat | commercial 0.35 marginal "
          f"(>6,000 kWh/month tier) - NO time-of-use component")
    print(f"\nDaily plant energy : {sum(load_kw):.1f} kWh/day")
    print(f"Load peak          : {max(load_kw):.1f} kW at "
          f"{load_kw.index(max(load_kw)):02d}:00")
    solar_hours = [h for h in range(24) if pv_norm[h] > 0]
    print(f"Solar window       : {min(solar_hours):02d}:00 - {max(solar_hours):02d}:00")
    print(f"\nWritten -> {os.path.relpath(out_path, ROOT)}   (24 hourly rows + 1 header)")

    # Round-trip check: re-read the CSV we just wrote and confirm the dashboard
    # arrays are generated from exactly that data, with no divergence.
    with open(out_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    csv_load = [round(float(r["Facility_Load_kW"]))    for r in rows]
    csv_pv   = [round(float(r["PV_Norm_Factor"]), 2)   for r in rows]
    js_load  = [int(f"{v:.0f}")   for v in load_kw]
    js_pv    = [float(f"{v:.2f}") for v in pv_norm]
    assert len(rows) == 24, f"expected 24 hourly rows, found {len(rows)}"
    assert csv_load == js_load, "BASE_LOAD_KW does not match the CSV"
    assert csv_pv   == js_pv,   "RIYADH_PV_NORM does not match the CSV"
    print("Dashboard array check : BASE_LOAD_KW and RIYADH_PV_NORM match the CSV exactly (24/24 hours)")

    print("\n--- JS arrays for the dashboard (paste-ready) ---")
    print("const BASE_LOAD_KW = [" + ", ".join(f"{v:.0f}" for v in load_kw) + "];")
    print("const RIYADH_PV_NORM = [" + ", ".join(f"{v:.2f}" for v in pv_norm) + "];")


if __name__ == "__main__":
    main()
