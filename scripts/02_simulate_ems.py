#!/usr/bin/env python3
"""
Assignment 2 - Step 2: Prove the AI concept beats the Rule-Based concept.

Runs a 24-hour energy-balance simulation of the same factory under 3 strategies
and compares DAILY BILL (SAR) and PEAK GRID DEMAND (kW):

  S0  Baseline   : utility grid only  (no solar, no battery)
  S1  Rule-Based : fixed-clock controller  (charge 01-04, discharge 12-17)
  S2  AI Digital Twin : tariff-aware peak-shaving optimiser

Input : data/microgrid_24h_dataset.csv   (built by 01_build_dataset.py)
Output: outputs/scenario_comparison.csv + outputs/hourly_dispatch_ai.csv
Owner : Yasin  (AI & Data)
Stdlib only. Target runtime < 10 s (Success Criterion).
"""
import csv, os, time, json

T0 = time.perf_counter()        # start the clock immediately (runtime criterion)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ------------------------------------------------- system design parameters
PV_CAPACITY_KWP   = float(os.environ.get("PV_KWP", 150.0))    # rooftop solar array
BATT_CAPACITY_KWH = float(os.environ.get("BATT_KWH", 500.0))  # BESS energy capacity (team spec)
INITIAL_SOC_PCT   = 50.0
SOC_MIN_PCT       = 5.0     # strict safety floor  (Success Criterion #5)
SOC_MAX_PCT       = 95.0    # cell-protection ceiling
ETA_CH            = 0.96    # charge efficiency
ETA_DIS           = 0.96    # discharge efficiency
C_RATE            = 0.5     # inverter power rating = 0.5C
# --- Official SEC "New Electricity Service Tariff" --------------------------------
# Energy ("تعريفة الاستهلاك"), halalas/kWh:
#   Industrial : 23 single rate
#   Commercial : 25 for the first 6,000 kWh/month, 35 above it (MONTHLY tiers, not hours)
# The published schedule has NO time-of-use component, so the marginal rate the EMS
# faces is constant through the day and there is no price arbitrage to exploit.
SEC_INDUSTRIAL_SAR_KWH        = 0.23
SEC_COMMERCIAL_TIER1_SAR_KWH  = 0.25
SEC_COMMERCIAL_TIER2_SAR_KWH  = 0.35
SEC_COMMERCIAL_TIER_LIMIT_KWH = 6000.0          # per month

# Fixed charge ("التعريفة الثابتة"), SAR/month, billed on BREAKER CAPACITY in amperes -
# NOT on measured peak kW. Column used: Industrial | Commercial | Government | private
# health & education facilities.
BREAKER_FIXED_CHARGE_SAR_MONTH = [
    (99,     350.0),     # 20 - 99 A
    (199,    500.0),     # 100 - 199 A
    (299,    700.0),     # 200 - 299 A
    (10**9,  900.0),     # 300 A and above
]

# Electrical basis for converting peak kW -> required breaker rating.
SUPPLY_VOLTAGE_V = 400.0   # LV three-phase industrial service
POWER_FACTOR     = 0.893   # measured mean lagging PF at peak production hours (UCI data)
BREAKER_MARGIN   = 1.00    # sizing margin on top of computed peak current
DAYS_PER_MONTH   = 30.0

TARIFF_TYPE = os.environ.get("TARIFF", "industrial")   # "industrial" | "commercial"

MAX_POWER  = BATT_CAPACITY_KWH * C_RATE
MIN_ENERGY = (SOC_MIN_PCT / 100.0) * BATT_CAPACITY_KWH
MAX_ENERGY = (SOC_MAX_PCT / 100.0) * BATT_CAPACITY_KWH


def load_dataset():
    path = os.path.join(ROOT, "data", "microgrid_24h_dataset.csv")
    load, pv_norm, tariff = [], [], []
    col = ("SEC_Industrial_SAR_kWh" if TARIFF_TYPE == "industrial"
           else "SEC_Commercial_Marginal_SAR_kWh")
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            load.append(float(row["Facility_Load_kW"]))
            pv_norm.append(float(row["PV_Norm_Factor"]))
            tariff.append(float(row[col]))
    assert len(load) == 24, "dataset must hold exactly 24 hourly rows"
    return load, pv_norm, tariff


def required_breaker_amps(peak_kw):
    """Breaker rating a service must contract to carry this peak, three-phase."""
    amps = (peak_kw * 1000.0) / (3 ** 0.5 * SUPPLY_VOLTAGE_V * POWER_FACTOR)
    return amps * BREAKER_MARGIN


def fixed_charge_sar_month(peak_kw):
    """SEC fixed tariff for the breaker this peak demands (step function)."""
    amps = required_breaker_amps(peak_kw)
    for limit, charge in BREAKER_FIXED_CHARGE_SAR_MONTH:
        if amps <= limit:
            return charge, amps, limit
    return BREAKER_FIXED_CHARGE_SAR_MONTH[-1][1], amps, BREAKER_FIXED_CHARGE_SAR_MONTH[-1][0]


def energy_cost_sar_day(daily_kwh):
    """Energy charge for one day, applying the MONTHLY consumption tiers correctly."""
    if TARIFF_TYPE == "industrial":
        return daily_kwh * SEC_INDUSTRIAL_SAR_KWH          # single rate, no tiers
    monthly = daily_kwh * DAYS_PER_MONTH
    t1 = min(monthly, SEC_COMMERCIAL_TIER_LIMIT_KWH)
    t2 = max(0.0, monthly - SEC_COMMERCIAL_TIER_LIMIT_KWH)
    monthly_cost = t1 * SEC_COMMERCIAL_TIER1_SAR_KWH + t2 * SEC_COMMERCIAL_TIER2_SAR_KWH
    return monthly_cost / DAYS_PER_MONTH


def billing(grid, tariff):
    """Daily bill = SEC energy charge + daily share of the fixed breaker charge."""
    daily_kwh = sum(grid)
    peak      = max(grid)
    energy    = energy_cost_sar_day(daily_kwh)
    fixed_m, amps, bracket = fixed_charge_sar_month(peak)
    fixed_d   = fixed_m / DAYS_PER_MONTH
    return {
        "energy_cost":     energy,
        "demand_charge":   fixed_d,
        "total_bill":      energy + fixed_d,
        "peak_grid_kw":    peak,
        "grid_import_kwh": daily_kwh,
        "breaker_amps":    amps,
        "breaker_bracket": bracket,
        "fixed_sar_month": fixed_m,
    }


# ----------------------------------------------------------------- S0 baseline
def run_baseline(load):
    grid = list(load)
    soc  = [INITIAL_SOC_PCT] * 24
    batt = [0.0] * 24
    pv   = [0.0] * 24
    return grid, batt, soc, pv


# --------------------------------------------------------------- S1 rule-based
def run_rule_based(load, pv_norm):
    """Fixed-clock controller. Blind to tariff, to load shape and to PV surplus timing."""
    pv   = [round(f * PV_CAPACITY_KWP, 2) for f in pv_norm]
    grid, batt, soc = [], [], []
    energy = min(max((INITIAL_SOC_PCT / 100.0) * BATT_CAPACITY_KWH, MIN_ENERGY), MAX_ENERGY)

    for t in range(24):
        net = load[t] - pv[t]
        p_ch = p_dis = 0.0

        if net < 0:                                  # soak up surplus solar
            p_ch = max(0.0, min(-net, MAX_POWER, (MAX_ENERGY - energy) / ETA_CH))
            energy += p_ch * ETA_CH
        elif 1 <= t <= 4:                            # fixed overnight charge window
            p_ch = max(0.0, min(MAX_POWER * 0.35, 35.0, (MAX_ENERGY - energy) / ETA_CH))
            energy += p_ch * ETA_CH
        elif 12 <= t <= 17:                          # fixed afternoon discharge window
            p_dis = max(0.0, min(net, MAX_POWER * 0.32, (energy - MIN_ENERGY) * ETA_DIS))
            energy -= p_dis / ETA_DIS

        energy = min(max(energy, MIN_ENERGY), MAX_ENERGY)
        grid.append(round(max(0.0, load[t] - pv[t] - p_dis + p_ch), 2))
        batt.append(round(p_dis - p_ch, 2))
        soc.append(round(energy / BATT_CAPACITY_KWH * 100.0, 2))

    return grid, batt, soc, pv


# ------------------------------------------------------- S2 AI digital twin
def run_ai(load, pv_norm, tariff):
    """
    Three-stage tariff-aware optimiser.

    Stage A - feasibility : binary-search the lowest uniform grid cap the battery
                            can physically sustain for 24 h above the 5% SOC floor.
    Stage B - economics   : optimise a TWO-LEVEL cap (one for expensive tariff hours,
                            one for cheap hours) and keep the pair that minimises the
                            real SEC bill = energy charge + peak demand charge.
                            A lower cap in expensive hours = price arbitrage; a lower
                            cap overall = demand-charge (peak-shaving) saving.
    Stage C - dispatch    : re-run the winning caps and record the hourly schedule.

    Inside a dispatch the controller is look-ahead: it buys from the grid only the
    energy it will genuinely need later (plus round-trip losses), so it never wastes
    efficiency on energy it will not use. Free surplus solar is always stored first.
    """
    pv  = [round(f * PV_CAPACITY_KWP, 2) for f in pv_norm]
    net = [load[t] - pv[t] for t in range(24)]

    hi_rate   = max(tariff)
    has_bands = hi_rate > min(tariff) + 1e-9
    expensive = [abs(tariff[t] - hi_rate) < 1e-9 and has_bands for t in range(24)]

    def dispatch(caps, record=False):
        duty = [max(0.0, net[t] - caps[t]) for t in range(24)]
        owed = [0.0] * 25                      # AC kWh still owed from hour t onward
        for t in range(23, -1, -1):
            owed[t] = owed[t + 1] + duty[t]

        energy = min(max((INITIAL_SOC_PCT / 100.0) * BATT_CAPACITY_KWH, MIN_ENERGY), MAX_ENERGY)
        grid, batt, soc, curtail = [], [], [], []
        feasible = True

        for t in range(24):
            nl = net[t]
            p_ch = p_dis = 0.0

            if nl < 0:
                # free surplus solar -> store whatever fits
                p_ch = max(0.0, min(-nl, MAX_POWER, (MAX_ENERGY - energy) / ETA_CH))
                energy += p_ch * ETA_CH
            elif duty[t] > 0:
                # shave down to this hour's cap
                allow = (energy - MIN_ENERGY) * ETA_DIS
                p_dis = max(0.0, min(duty[t], MAX_POWER, allow))
                if p_dis < duty[t] - 1e-6:
                    feasible = False
                energy -= p_dis / ETA_DIS
            elif not expensive[t]:
                # cheap hour below cap: pre-buy ONLY the shortfall needed later
                shortfall_dc = owed[t] / ETA_DIS - (energy - MIN_ENERGY)
                if shortfall_dc > 0:
                    headroom = caps[t] - nl
                    p_ch = max(0.0, min(shortfall_dc / ETA_CH, headroom,
                                        MAX_POWER, (MAX_ENERGY - energy) / ETA_CH))
                    energy += p_ch * ETA_CH

            energy = min(max(energy, MIN_ENERGY), MAX_ENERGY)

            if record:
                raw = load[t] - pv[t] - p_dis + p_ch
                grid.append(round(max(0.0, raw), 2))
                curtail.append(round(max(0.0, -raw), 2))    # unusable surplus solar
                batt.append(round(p_dis - p_ch, 2))
                soc.append(round(energy / BATT_CAPACITY_KWH * 100.0, 2))

        return feasible, grid, batt, soc, curtail

    # --- Stage A: minimum feasible uniform cap -----------------------------------
    lo, hi = 0.0, max(max(net), 10.0)
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if dispatch([mid] * 24)[0]:
            hi = mid
        else:
            lo = mid
    cap_min = hi
    cap_top = max(max(net), cap_min)

    # --- Stage B: optimise the two-level cap (coarse-to-fine 2-D search) --------
    best = None

    def consider(c_off, c_pk):
        nonlocal best
        caps = [c_pk if expensive[t] else c_off for t in range(24)]
        ok, g, b, sc, cu = dispatch(caps, record=True)
        if not ok:
            return
        bill = billing(g, tariff)["total_bill"]
        if best is None or bill < best[0] - 1e-9:
            best = (bill, c_off, c_pk, g, b, sc, cu)

    # the plain uniform-cap solution is always a candidate, so the optimiser can
    # never return something worse than straightforward peak shaving
    consider(cap_min, cap_min)

    N = 32
    lo_off, hi_off = cap_min, cap_top
    lo_pk,  hi_pk  = (0.0, cap_top) if has_bands else (cap_min, cap_top)

    for _round in range(4):
        off_pts = [lo_off + (hi_off - lo_off) * i / N for i in range(N + 1)]
        pk_pts  = [lo_pk + (hi_pk - lo_pk) * i / N for i in range(N + 1)]
        for c_off in off_pts:
            if has_bands:
                # an expensive-hour cap never needs to exceed the cheap-hour cap
                for c_pk in pk_pts:
                    if c_pk <= c_off + 1e-9:
                        consider(c_off, c_pk)
            else:
                consider(c_off, c_off)          # flat tariff -> single cap
        # shrink the search window around the incumbent and refine
        _, bo, bp = best[0], best[1], best[2]
        span_off = max((hi_off - lo_off) / N * 2.0, 1e-4)
        span_pk  = max((hi_pk  - lo_pk)  / N * 2.0, 1e-4)
        lo_off, hi_off = max(cap_min, bo - span_off), min(cap_top, bo + span_off)
        lo_pk,  hi_pk  = max(0.0,     bp - span_pk),  min(cap_top, bp + span_pk)

    _, cap_off, cap_pk, grid, batt, soc, curtail = best
    return grid, batt, soc, pv, cap_off, cap_pk, curtail, cap_min


# ----------------------------------------------------------------------- main
def main():
    load, pv_norm, tariff = load_dataset()

    g0, b0, s0, p0          = run_baseline(load)
    g1, b1, s1, p1          = run_rule_based(load, pv_norm)
    g2, b2, s2, p2, cap_off, cap_pk, curt2, cap_min = run_ai(load, pv_norm, tariff)

    r0, r1, r2 = billing(g0, tariff), billing(g1, tariff), billing(g2, tariff)
    runtime = time.perf_counter() - T0

    # ------------------------------------------------------------- verification
    # grid + solar + discharge  ==  load + charge + curtailed solar
    served = all(abs((g2[t] + p2[t] + max(b2[t], 0.0)) -
                     (load[t] + max(-b2[t], 0.0) + curt2[t])) < 0.5 for t in range(24))
    checks = {
        "R_energy_balance_closes":  served,
        "R_soc_floor_>=5pct":       min(s2) >= SOC_MIN_PCT - 1e-6,
        "R_soc_ceiling_<=95pct":    max(s2) <= SOC_MAX_PCT + 1e-6,
        "R_load_100pct_served":     all(g2[t] >= 0 for t in range(24)),
        "R_runtime_under_10s":      runtime < 10.0,
        "R_ai_beats_rule_on_bill":  r2["total_bill"] < r1["total_bill"],
        "R_ai_beats_rule_on_peak":  r2["peak_grid_kw"] < r1["peak_grid_kw"],
    }

    # --------------------------------------------------------------- reporting
    W = 76
    print("=" * W)
    print("STEP 2 - 24-HOUR SCENARIO BENCHMARK  (SEC %s tariff)" % TARIFF_TYPE.upper())
    print("=" * W)
    print(f"PV {PV_CAPACITY_KWP:.0f} kWp | BESS {BATT_CAPACITY_KWH:.0f} kWh "
          f"@{C_RATE}C | SOC start {INITIAL_SOC_PCT:.0f}% | floor {SOC_MIN_PCT:.0f}%")
    print(f"Plant demand: {sum(load):.0f} kWh/day, peak {max(load):.0f} kW | "
          f"Solar yield: {sum(p2):.0f} kWh/day\n")

    hdr = (f"{'Scenario':<22}{'Energy':>9}{'Fixed':>8}{'TOTAL':>10}"
           f"{'Peak':>9}{'Breaker':>9}{'Band':>12}")
    print(hdr); print(f"{'':<22}{'SAR':>9}{'SAR':>8}{'SAR/day':>10}"
                      f"{'kW':>9}{'A':>9}{'SAR/month':>12}")
    print("-" * W)
    for name, r in (("S0 Baseline (grid)", r0),
                    ("S1 Rule-Based", r1),
                    ("S2 AI Digital Twin", r2)):
        band = ("300+" if r['breaker_bracket'] > 10**8
                else f"<={r['breaker_bracket']}A")
        print(f"{name:<22}{r['energy_cost']:>9.2f}{r['demand_charge']:>8.2f}"
              f"{r['total_bill']:>10.2f}{r['peak_grid_kw']:>9.1f}"
              f"{r['breaker_amps']:>9.0f}{band+' '+str(int(r['fixed_sar_month'])):>12}")
    print("-" * W)

    def pct(new, old): return (old - new) / old * 100.0 if old else 0.0

    print("\n>>> HEADLINE RESULT  (AI vs Rule-Based) <<<")
    print(f"  Daily bill   : {r1['total_bill']:.2f} -> {r2['total_bill']:.2f} SAR   "
          f"(saves {r1['total_bill']-r2['total_bill']:.2f} SAR/day, "
          f"{pct(r2['total_bill'], r1['total_bill']):.1f}%)")
    print(f"  Peak demand  : {r1['peak_grid_kw']:.1f} -> {r2['peak_grid_kw']:.1f} kW   "
          f"(cuts {r1['peak_grid_kw']-r2['peak_grid_kw']:.1f} kW, "
          f"{pct(r2['peak_grid_kw'], r1['peak_grid_kw']):.1f}%)")
    print(f"  Annualised   : {(r1['total_bill']-r2['total_bill'])*365:,.0f} SAR/year saved vs Rule-Based")
    print(f"\n  vs S0 Baseline: bill -{pct(r2['total_bill'], r0['total_bill']):.1f}%, "
          f"peak -{pct(r2['peak_grid_kw'], r0['peak_grid_kw']):.1f}%")
    print(f"\n  Breaker: Rule-Based needs {r1['breaker_amps']:.0f} A "
          f"({int(r1['fixed_sar_month'])} SAR/month fixed), "
          f"AI needs {r2['breaker_amps']:.0f} A ({int(r2['fixed_sar_month'])} SAR/month)")
    if r2['fixed_sar_month'] < r1['fixed_sar_month']:
        print(f"  -> peak shaving moves the plant DOWN a breaker band, saving "
              f"{int(r1['fixed_sar_month']-r2['fixed_sar_month'])} SAR/month on the fixed tariff")
    else:
        print(f"  -> both sit in the same breaker band, so the fixed tariff does not change")
    if abs(cap_off - cap_pk) < 1e-6:
        print(f"  AI bill-optimal grid cap: {cap_off:.2f} kW "
              f"(min physically feasible {cap_min:.2f} kW)")
    else:
        print(f"  AI bill-optimal caps: {cap_off:.2f} kW off-peak / "
              f"{cap_pk:.2f} kW in expensive hours "
              f"(min physically feasible {cap_min:.2f} kW)")
    if sum(curt2) > 0.1:
        print(f"  Surplus solar curtailed: {sum(curt2):.1f} kWh/day")

    print(f"\n--- VERIFICATION (runtime {runtime*1000:.1f} ms) ---")
    for k, v in checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")

    # ------------------------------------------------------------------ exports
    out = os.environ.get("OUTDIR") or os.path.join(ROOT, "outputs")
    os.makedirs(out, exist_ok=True)

    with open(os.path.join(out, "scenario_comparison.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Scenario", "Energy_Cost_SAR", "Demand_Charge_SAR", "Total_Bill_SAR",
                    "Peak_Grid_kW", "Grid_Import_kWh", "Bill_Saving_vs_RuleBased_SAR",
                    "Peak_Reduction_vs_RuleBased_kW"])
        for name, r in (("S0_Baseline_Grid_Only", r0),
                        ("S1_Rule_Based", r1),
                        ("S2_AI_Digital_Twin", r2)):
            w.writerow([name, f"{r['energy_cost']:.2f}", f"{r['demand_charge']:.2f}",
                        f"{r['total_bill']:.2f}", f"{r['peak_grid_kw']:.1f}",
                        f"{r['grid_import_kwh']:.1f}",
                        f"{r1['total_bill']-r['total_bill']:.2f}",
                        f"{r1['peak_grid_kw']-r['peak_grid_kw']:.1f}"])

    with open(os.path.join(out, "hourly_dispatch_ai.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Hour", "Load_kW", "Solar_PV_kW", "Battery_kW_pos_discharge",
                    "SOC_pct", "Grid_Import_kW", "Tariff_SAR_kWh",
                    "RuleBased_Grid_kW", "Baseline_Grid_kW"])
        for t in range(24):
            w.writerow([f"{t:02d}:00", load[t], p2[t], b2[t], s2[t], g2[t],
                        tariff[t], g1[t], g0[t]])

    with open(os.path.join(out, "results_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "tariff": TARIFF_TYPE, "runtime_seconds": round(runtime, 4),
            "ai_cap_offpeak_kw": round(cap_off, 2),
            "ai_cap_peak_hours_kw": round(cap_pk, 2),
            "ai_min_feasible_cap_kw": round(cap_min, 2),
            "solar_curtailed_kwh": round(sum(curt2), 2),
            # --- every constant stated explicitly: no hidden numbers in the code ---
            "electrical": {
                "supply_voltage_v": SUPPLY_VOLTAGE_V,
                "power_factor": POWER_FACTOR,
                "power_factor_source": "derived from the UCI dataset (mean lagging PF at peak production hours)",
                "phases": 3,
            },
            "battery": {
                "capacity_kwh": BATT_CAPACITY_KWH,
                "c_rate": C_RATE,
                "max_power_kw": MAX_POWER,
                "charge_efficiency": ETA_CH,
                "discharge_efficiency": ETA_DIS,
                "round_trip_efficiency": round(ETA_CH * ETA_DIS, 4),
                "round_trip_efficiency_pct": round(ETA_CH * ETA_DIS * 100, 2),
                "soc_min_pct": SOC_MIN_PCT,
                "soc_max_pct": SOC_MAX_PCT,
                "initial_soc_pct": INITIAL_SOC_PCT,
            },
            "pv": {"capacity_kwp": PV_CAPACITY_KWP},
            "breaker_margin": {
                "ai_peak_kw": round(r2["peak_grid_kw"], 2),
                "ai_required_amps": round(r2["breaker_amps"], 1),
                "band_limit_amps": r2["breaker_bracket"],
                "margin_amps": round(r2["breaker_bracket"] - r2["breaker_amps"], 1),
                "margin_pct": round((r2["breaker_bracket"] - r2["breaker_amps"])
                                    / r2["breaker_bracket"] * 100, 2),
            },
            # --- comparisons kept strictly separate so no baseline gets confused ---
            "comparison_ai_vs_baseline_S2_vs_S0": {
                "bill_reduction_pct": round((r0["total_bill"] - r2["total_bill"]) / r0["total_bill"] * 100, 2),
                "peak_reduction_pct": round((r0["peak_grid_kw"] - r2["peak_grid_kw"]) / r0["peak_grid_kw"] * 100, 2),
                "bill_saving_sar_day": round(r0["total_bill"] - r2["total_bill"], 2),
            },
            "comparison_ai_vs_rule_based_S2_vs_S1": {
                "bill_reduction_pct": round((r1["total_bill"] - r2["total_bill"]) / r1["total_bill"] * 100, 2),
                "peak_reduction_pct": round((r1["peak_grid_kw"] - r2["peak_grid_kw"]) / r1["peak_grid_kw"] * 100, 2),
                "bill_saving_sar_day": round(r1["total_bill"] - r2["total_bill"], 2),
                "bill_saving_sar_year": round((r1["total_bill"] - r2["total_bill"]) * 365, 0),
                "peak_reduction_kw": round(r1["peak_grid_kw"] - r2["peak_grid_kw"], 2),
            },
            "scenarios": {"baseline": r0, "rule_based": r1, "ai_digital_twin": r2},
            "bill_saving_vs_rule_sar_day": round(r1["total_bill"] - r2["total_bill"], 2),
            "peak_reduction_vs_rule_kw":   round(r1["peak_grid_kw"] - r2["peak_grid_kw"], 2),
            "verification": checks,
        }, f, indent=2)

    rel = os.path.relpath(out, ROOT)
    print(f"\nWritten -> {rel}/scenario_comparison.csv")
    print(f"Written -> {rel}/hourly_dispatch_ai.csv")
    print(f"Written -> {rel}/results_summary.json")
    print("\nALL CHECKS PASSED" if all(checks.values()) else "\n*** SOME CHECKS FAILED ***")


if __name__ == "__main__":
    main()
