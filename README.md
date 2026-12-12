# Digital Twin Smart Microgrid EMS — Data & AI Optimisation Workstream

**Course project — final report**
**Workstream owner:** Yacine Elkeikeli — AI & Data (back-end, data pipeline, optimiser)

A 24-hour energy-management simulation for a Riyadh industrial facility with rooftop PV and
battery storage. It compares three control strategies against the official Saudi Electricity
Company (SEC) tariff and proves that an AI optimiser beats a conventional rule-based
controller on both electricity cost and peak demand.

---

## Headline result (SEC Industrial tariff · 150 kWp PV · 500 kWh BESS)

| Scenario | Bill SAR/day | Peak kW | Breaker current | SEC fixed band |
|---|---|---|---|---|
| S0 — Grid only (no PV, no battery) | 773.42 | 282.00 | 455.8 A | 300+ A → 900 SAR/mo |
| S1 — Rule-Based controller | 486.89 | 203.91 | 329.6 A | 300+ A → 900 SAR/mo |
| **S2 — AI Digital Twin** | **462.90** | **121.48** | **196.4 A** | **100–199 A → 500 SAR/mo** |

- **AI vs Rule-Based (S2 vs S1):** −23.99 SAR/day (**−4.93 %**), −82.43 kW peak (**−40.42 %**) ≈ **8,756 SAR/year**
- **AI vs Grid-only (S2 vs S0):** −310.52 SAR/day (**−40.15 %**), peak **−56.92 %** ≈ **113,340 SAR/year**
- **Breaker safety margin:** 196.4 A against the 199 A band limit — **2.6 A (1.33 %) margin**, PASS
- **System parameters:** 400 V three-phase, PF 0.893, battery round-trip efficiency **92.16 %** (0.96 × 0.96)
- **Voltage criterion:** **±5 % SEC/IEC** (tightened from the initial ±20 % project limit). Simulated
  bus voltage stays within 0.965–1.012 p.u., a ±3.5 % deviation.

### The three concepts compared

| | Concept | Nature |
|---|---|---|
| **C1** | AI Digital Twin decision-support system | software only — this repository |
| **C2** | Traditional rule-based controller (fixed 12:00–17:00 window) | software only |
| **C3** | Commercial hardware EMS / PLC | purchased hardware |

The dashboard's third tab scores all three against six weighted criteria (1–5 scale).
C1 wins at 4.85 / 5.00, against 3.50 for C3 and 3.35 for C2.

### Execution time

**6.7 ± 0.2 ms** (n = 30, min 6.6 ms, max 7.4 ms), measured with `time.perf_counter()` on an
otherwise idle machine (**system load average 2.83** on 8 cores) — roughly **1,490× inside**
the < 10 s requirement. Figures taken verbatim from `outputs/benchmark_30_trials.csv`.

**On determinism — stated precisely.** The *computed results* are deterministic: the bill,
the peak demand and the full 24-hour dispatch schedule are identical on every run and on every
machine. **Execution time is not** — it depends on the host CPU and on how loaded the machine
is, and the same code has measured anywhere from 6.7 ms on an idle laptop to 15.3 ms on a
heavily loaded one. Any quoted timing must therefore carry its measurement conditions.

**Cross-version check.** Running on Python 3.12.3 (Linux) against Python 3.9.6 (macOS)
produces a **byte-identical** `hourly_dispatch_ai.csv` and identical bill and peak figures.
The only observed variation is up to **0.1 kWh** of floating-point rounding in the displayed
grid-import total (1940.1 vs 1940.2 kWh), which does not affect any reported result.

---

## Quick start

**Python 3.9.6** (any 3.7+ works). **No installation, no `pip install`** — Python 3 standard library only.

One command runs everything:

```bash
./scripts/run_all.sh
```

```bash
git clone https://github.com/Yacine-mostafa/IDP.git
cd IDP

./scripts/run_all.sh                    # runs everything, compact summary

# or step by step:
python3 scripts/01_build_dataset.py     # merge the 3 sources -> data/microgrid_24h_dataset.csv
python3 scripts/02_simulate_ems.py      # run the 3-scenario benchmark -> outputs/
python3 scripts/03_benchmark.py 30      # 30-trial execution-time test -> outputs/
```

Optional variants (environment variables):

```bash
TARIFF=commercial python3 scripts/02_simulate_ems.py    # SEC commercial tariff
BATT_KWH=400 python3 scripts/02_simulate_ems.py         # different battery size
PV_KWP=200   python3 scripts/02_simulate_ems.py         # different array size
OUTDIR=/tmp/run python3 scripts/02_simulate_ems.py      # write results elsewhere
```

### Troubleshooting

**`python3: command not found`**
Python 3 is not on your PATH. On macOS install the Xcode command-line tools with
`xcode-select --install`; on Windows install Python from python.org and tick
*"Add Python to PATH"* during setup. Check with `python3 --version` (any 3.7+ works).
On some Windows setups the command is `py` or `python` instead of `python3`.

**`FileNotFoundError: ... data/raw/Steel_industry_data.csv`**
You are running the script from the wrong directory. The scripts resolve data paths relative
to the repository root, so `cd` into the cloned `IDP` folder first and run them as
`python3 scripts/01_build_dataset.py` — not from inside `scripts/`.

**`ModuleNotFoundError`**
This should not happen: the project imports only the Python standard library. If you see it,
you are running a modified copy, or a file named after a standard module (e.g. `csv.py`,
`json.py`) is sitting in the working directory and shadowing the real one. Remove or rename it.

**The numbers differ from the report**
Check which tariff and capacities you ran with. The defaults are SEC industrial, 150 kWp PV
and 500 kWh BESS; the environment variables `TARIFF`, `PV_KWP` and `BATT_KWH` override them.
Execution *time* will legitimately differ on a loaded machine — see the note on measurement
conditions below — but the computed bill and peak are deterministic and should match exactly.

### The seven automated constraint checks

`02_simulate_ems.py` asserts all seven on every run and prints PASS/FAIL for each. A failure
is fatal — the result is never reported as valid.

| # | Check | What it proves |
|---|---|---|
| 1 | `R_energy_balance_closes` | For all 24 hours, `grid + solar + discharge = load + charge + curtailed`, within 0.5 kW. Nothing is created or lost. |
| 2 | `R_soc_floor_>=5pct` | Battery never discharges below the 5 % safety floor. |
| 3 | `R_soc_ceiling_<=95pct` | Battery never charges above the 95 % cell-protection ceiling. |
| 4 | `R_load_100pct_served` | Grid import never goes negative — the facility load is met in full every hour, zero load shedding. |
| 5 | `R_runtime_under_10s` | Total execution completes inside the 10-second requirement. |
| 6 | `R_ai_beats_rule_on_bill` | The AI controller's daily bill is strictly lower than the rule-based controller's. |
| 7 | `R_ai_beats_rule_on_peak` | The AI controller's peak grid demand is strictly lower than the rule-based controller's. |

**Expected output: `7/7 constraint checks passed` and `ALL CHECKS PASSED`.**

Note on timing: checks 1–4, 6 and 7 are deterministic and produce byte-identical results on
any machine. Check 5 (runtime) is machine- and load-dependent — see the benchmark note below.

---

## Folder structure

```
IDP/
├── README.md                    This file
├── requirements.txt             Confirms: standard library only
├── data/
│   ├── raw/                     Unmodified source data as downloaded
│   │   ├── pvgis_riyadh_SA3_2022_2023.csv    [S1] PVGIS-SARAH3, 17,520 hourly records
│   │   ├── pvgis_riyadh_SA3_2022_2023.json   [S1] same series, JSON form
│   │   └── Steel_industry_data.csv           [S2] UCI, 35,040 records @ 15-min
│   └── microgrid_24h_dataset.csv             THE LOCKED 24-HOUR FILE (team input)
├── scripts/
│   ├── 01_build_dataset.py      Merges the 3 sources into the 24-hour table
│   ├── 02_simulate_ems.py       3-scenario simulation + optimiser + billing
│   └── 03_benchmark.py          30-trial execution-time benchmark
├── outputs/
│   ├── scenario_comparison.csv  Bill + peak for S0 / S1 / S2
│   ├── hourly_dispatch_ai.csv   24-hour AI dispatch schedule (input to the dashboard)
│   ├── results_summary.json     Machine-readable results + verification flags
│   ├── benchmark_30_trials.csv  All 30 timing trials + statistics
│   └── commercial/              Same outputs under the SEC commercial tariff
└── docs/
    ├── Yasin_AI_Inputs_Outputs.md   Report section: AI inputs & outputs
    ├── AI_tools_disclosure.md       Academic integrity disclosure
    └── formatted/                   Word / HTML / image versions
```

---

## Key functions

### `01_build_dataset.py`
| Function | Purpose |
|---|---|
| `load_pvgis_profile(path)` | Reads PVGIS irradiance, converts UTC→Riyadh (+3), applies the NOCT cell-temperature model, returns the 24-hour normalised PV profile |
| `load_uci_profile(path)` | Reads UCI 15-min meter data, corrects interval-END timestamps, aggregates to hourly weekday means |
| `sec_tariff(hour, type)` | Returns the marginal SEC energy rate in SAR/kWh |
| `main()` | Merges all three sources and writes `microgrid_24h_dataset.csv` |

### `02_simulate_ems.py`
| Function | Purpose |
|---|---|
| `load_dataset()` | Loads the 24-hour merged table |
| `required_breaker_amps(kw)` | Converts peak kW to service breaker amperes (3-phase, 400 V, PF 0.893) |
| `fixed_charge_sar_month(kw)` | Maps the breaker rating to the SEC fixed-tariff band (step function) |
| `energy_cost_sar_day(kwh)` | Energy charge, applying SEC monthly consumption tiers correctly |
| `billing(grid, tariff)` | Total daily bill = energy charge + fixed charge; also returns peak and breaker |
| `run_baseline(load)` | S0 — grid-only, no PV, no battery |
| `run_rule_based(load, pv)` | S1 — fixed-clock controller (charge 01–04, discharge 12–17) |
| `run_ai(load, pv, tariff)` | S2 — three-stage tariff-aware optimiser (see the maths section of the report) |
| `main()` | Runs all three scenarios, verifies constraints, writes outputs |

### `03_benchmark.py`
| Function | Purpose |
|---|---|
| `one_trial(...)` | Times one complete optimisation pass with `time.perf_counter()` |
| `main()` | Runs 30 trials after one untimed warm-up, reports mean ± SD, min, max, median |

---

## Data sources

| Ref | Source | Detail |
|---|---|---|
| **[S1]** | European Commission **PVGIS** (PVGIS-SARAH3) | 24.550 °N / 46.900 °E, elev. 576 m, slope 24°, azimuth 4°, hourly 2022–2023 (17,520 records). Export is **irradiance only**, so PV electrical output is computed in `01_build_dataset.py` using an NOCT cell-temperature model (c-Si γ = −0.38 %/°C, 14 % system losses). Peak modelled cell temperature **72.1 °C** → **17.9 % derating**. |
| **[S2]** | **UCI Machine Learning Repository** — *Steel Industry Energy Consumption* | 35,040 records at 15-minute resolution, weekday profile. Timestamps are interval-END and handled accordingly. Real hourly peak 281.6 kW, used essentially unscaled (×1.0014) at the 282 kW facility rating. Measured lagging power factor 89.3 % at peak production hours, used for breaker sizing. |
| **[S3]** | **Saudi Electricity Company (SEC)** — published "New Electricity Service Tariff" | Energy: industrial **23 halalas/kWh** single rate; commercial 25 halalas up to 6,000 kWh/month, 35 above. These are **monthly consumption tiers, not time-of-day peak hours** — the schedule has **no time-of-use component**. Fixed charge is billed on **breaker capacity in amperes**: 350 / 500 / 700 / 900 SAR/month for 20–99 / 100–199 / 200–299 / 300+ A. |

---

## System design parameters

| Parameter | Value |
|---|---|
| PV array | 150 kWp |
| Battery (BESS) | 500 kWh, 0.5 C (250 kW inverter) |
| SOC limits | 5 % floor (hard safety) / 95 % ceiling |
| Round-trip efficiency | 96 % charge × 96 % discharge |
| Starting SOC | 50 % |
| Supply | 400 V three-phase, PF 0.893 |

---

## Standards followed

- **PEP 8** — Python style (4-space indent, snake_case, ≤ 99-char lines, module docstrings)
- **RFC 4180** — CSV format, written via the standard `csv` module
- **RFC 8259** — JSON format, written via the standard `json` module
- **UTF-8** — explicit encoding on every file read and write (with `utf-8-sig` for BOM-bearing sources)

## Licence / cost

All tools used are free: Python (PSF licence), Git, GitHub, VS Code. **Total cost: 0 SAR.**
