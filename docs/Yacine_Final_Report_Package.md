# Final Report — Yacine's Workstream (AI, Data & Back-End)

> Everything below is produced from code that runs on the real source data.
> Items marked **[CONFIRM]** need Yacine to verify or fill in personally.

---

## 1. Personal details and signature

| Item | Value |
|---|---|
| Full name | **[CONFIRM — as registered at the university]** |
| Student number | **[CONFIRM]** |
| Signature image + date | **[CONFIRM — scan/photo on white background]** |
| Role | AI & Data workstream: data pipeline, optimisation engine, benchmarking |

**What I built myself (4 points):**
1. **Data pipeline** (`01_build_dataset.py`) — merged three independent real sources (PVGIS satellite irradiance, UCI metered plant load, SEC tariff schedule) into one validated 24-hour dataset, including a PV temperature-derating model and a timestamp-alignment correction.
2. **Optimisation engine** (`02_simulate_ems.py`) — designed and hand-coded the three-stage tariff-aware optimiser, the battery physics/SOC model, the SEC billing model (energy tiers + breaker-band fixed charge), and the three control strategies being compared.
3. **Verification & benchmarking** (`03_benchmark.py`) — built the automated constraint-checking suite (7 checks) and the 30-trial execution-time benchmark.
4. **Tariff correction & data contract** — identified and corrected two errors in the team's original tariff assumptions, and defined the CSV/JSON interface that the dashboard consumes.

**Share of total project work: [CONFIRM — suggest ~33%]**

---

## 2. GitHub repository

**Live and public: https://github.com/Yacine-mostafa/IDP**

Verified working for anyone: the repository was cloned fresh from GitHub into an empty
directory and all three scripts were run from scratch with no setup step. All constraint
checks passed on the clean clone.

```bash
git clone https://github.com/Yacine-mostafa/IDP.git
cd IDP
python3 scripts/01_build_dataset.py
python3 scripts/02_simulate_ems.py
python3 scripts/03_benchmark.py 30
```

### Folder structure
See `README.md` in the repository — it contains the full folder tree, the key-functions table, run instructions, data-source table, design parameters, and standards followed.

### requirements.txt
Present, and states explicitly: **no third-party packages**. The project runs on the Python 3 standard library only.

### Direct links to raw data

| File | Link |
|---|---|
| PVGIS irradiance (CSV) | https://github.com/Yacine-mostafa/IDP/blob/main/data/raw/pvgis_riyadh_SA3_2022_2023.csv |
| PVGIS irradiance (JSON) | https://github.com/Yacine-mostafa/IDP/blob/main/data/raw/pvgis_riyadh_SA3_2022_2023.json |
| UCI plant load | https://github.com/Yacine-mostafa/IDP/blob/main/data/raw/Steel_industry_data.csv |
| Merged 24-hour dataset | https://github.com/Yacine-mostafa/IDP/blob/main/data/microgrid_24h_dataset.csv |
| 30-trial benchmark | https://github.com/Yacine-mostafa/IDP/blob/main/outputs/benchmark_30_trials.csv |
| Final results (JSON) | https://github.com/Yacine-mostafa/IDP/blob/main/outputs/results_summary.json |

### Terminal screenshot
Run this one command and screenshot the whole window — it executes all three scripts in sequence:

```bash
cd ~/Desktop/IDP && python3 scripts/01_build_dataset.py && python3 scripts/02_simulate_ems.py && python3 scripts/03_benchmark.py 30
```

---

## 3. Mathematical formulation

### 3.1 Notation

| Symbol | Meaning | Unit |
|---|---|---|
| $t$ | hour index, $t = 0 \dots 23$ | h |
| $L_t$ | facility load | kW |
| $S_t$ | PV generation, $S_t = f_t \cdot P_{pv}$ | kW |
| $f_t$ | normalised PV factor $\in [0,1]$ | – |
| $G_t$ | grid import (decision outcome) | kW |
| $p^{ch}_t,\; p^{dis}_t$ | battery charge / discharge power | kW |
| $E_t$ | battery stored energy at start of hour $t$ | kWh |
| $C$ | battery capacity (500) | kWh |
| $\eta_{ch},\eta_{dis}$ | charge / discharge efficiency (0.96) | – |
| $P_{max}$ | inverter rating $= 0.5C = 250$ | kW |
| $\pi$ | SEC marginal energy rate (0.23) | SAR/kWh |
| $\kappa_t$ | curtailed surplus solar | kW |

### 3.2 Objective function

Minimise the **total daily electricity bill**, which has two distinct components:

$$\min_{p^{ch},\,p^{dis}} \quad B \;=\; \underbrace{\pi \sum_{t=0}^{23} G_t}_{\text{energy charge}} \;+\; \underbrace{\frac{1}{30}\,F\!\big(A(\max_t G_t)\big)}_{\text{fixed charge (daily share)}}$$

**Breaker current** from peak demand (three-phase):

$$A \;=\; \frac{1000 \cdot \max_t G_t}{\sqrt{3} \cdot V \cdot \cos\varphi}, \qquad V = 400\text{ V},\;\; \cos\varphi = 0.893$$

**Fixed charge** is a **step function** of that current, not a linear per-kW charge:

$$F(A) \;=\; \begin{cases}
350 & A \le 99 \\
500 & 99 < A \le 199 \\
700 & 199 < A \le 299 \\
900 & A > 299
\end{cases} \quad \text{SAR/month}$$

This step structure is the key modelling insight: reducing peak demand only pays when it crosses a band boundary.

For the **commercial** tariff the energy term instead uses monthly consumption tiers:

$$E_{month} = 30\sum_t G_t, \qquad
\text{cost} = 0.25\min(E_{month},6000) + 0.35\max(0,\,E_{month}-6000)$$

### 3.3 Battery state-of-charge update

$$E_{t+1} \;=\; E_t \;+\; \eta_{ch}\, p^{ch}_t \;-\; \frac{p^{dis}_t}{\eta_{dis}}, \qquad
SOC_t = \frac{E_t}{C}\times 100\%$$

### 3.4 Constraints

| # | Constraint | Expression |
|---|---|---|
| C1 | Power balance (every hour) | $G_t + S_t + p^{dis}_t = L_t + p^{ch}_t + \kappa_t$ |
| C2 | Load fully served, no export | $G_t \ge 0,\;\; \kappa_t \ge 0$ |
| C3 | SOC safety envelope | $0.05\,C \le E_t \le 0.95\,C$ |
| C4 | Inverter power limit | $0 \le p^{ch}_t \le P_{max},\quad 0 \le p^{dis}_t \le P_{max}$ |
| C5 | No simultaneous charge/discharge | $p^{ch}_t \cdot p^{dis}_t = 0$ |

### 3.5 Solution method — three-stage search

The problem is non-convex (the fixed charge is a step function), so it is solved by
**parameterising the dispatch with a grid-import cap** and searching over the cap.

Given a cap vector $c_t$, the hourly duty the battery must cover is
$d_t = \max(0,\, L_t - S_t - c_t)$, and the **look-ahead** obligation from hour $t$ onward is
$\;\omega_t = \sum_{k \ge t} d_k$.

The dispatch rule at each hour is then:

$$p^{ch}_t,\,p^{dis}_t = \begin{cases}
p^{ch}_t = \min\big(S_t - L_t,\; P_{max},\; \tfrac{E_{max}-E_t}{\eta_{ch}}\big) & \text{if } L_t - S_t < 0 \quad \text{(store free surplus solar)}\\[4pt]
p^{dis}_t = \min\big(d_t,\; P_{max},\; (E_t - E_{min})\eta_{dis}\big) & \text{if } d_t > 0 \quad \text{(shave to the cap)}\\[4pt]
p^{ch}_t = \min\big(\tfrac{\sigma_t}{\eta_{ch}},\; c_t - (L_t-S_t),\; P_{max},\; \tfrac{E_{max}-E_t}{\eta_{ch}}\big) & \text{otherwise, if } \sigma_t > 0
\end{cases}$$

where $\;\sigma_t = \dfrac{\omega_t}{\eta_{dis}} - (E_t - E_{min})\;$ is the **energy shortfall still
to be bought**. Charging only $\sigma_t$ is what prevents the optimiser from wasting round-trip
efficiency on energy it will never use — this single term is worth ~10 SAR/day.

**Stage A — feasibility.** Binary search (60 iterations) for the lowest *uniform* cap
$c_{min}$ the battery can physically sustain for all 24 h without breaking the 5 % floor.

**Stage B — economics.** Coarse-to-fine 2-D search (4 refinement rounds, 33×33 grid points
per round) over a two-level cap $(c_{off}, c_{peak})$ — one cap for cheap tariff hours, one for
expensive hours — keeping the pair that minimises the true bill $B$. The uniform solution
$(c_{min}, c_{min})$ is always evaluated first, so the optimiser can never return a result worse
than straightforward peak shaving.

**Stage C — dispatch.** Re-run the winning caps and record the hourly schedule.

**Result:** optimal cap **121.48 kW** (minimum physically feasible: 120.60 kW). The optimiser
stops slightly above the physical minimum because pushing lower costs more in round-trip
losses than it saves — it is already inside the cheapest reachable breaker band.

---

## 4. System block diagram

See `docs/formatted/system_block_diagram.svg` (and `.png`). Block descriptions:

| Block | Owner | Function | Inputs → Outputs |
|---|---|---|---|
| B1 PVGIS source | SE (Yacine) | Satellite irradiance + ambient temperature, Riyadh | — → `pvgis_*.csv` (17,520 rows) |
| B2 UCI source | SE (Yacine) | Real metered industrial load, 15-min | — → `Steel_industry_data.csv` (35,040 rows) |
| B3 SEC tariff model | SE (Yacine) | Published energy rates + fixed breaker bands | — → rate constants |
| B4 Data merge & PV model | SE (Yacine) | UTC→local shift, NOCT temperature derating, interval-END correction, hourly aggregation | B1,B2,B3 → `microgrid_24h_dataset.csv` |
| B5 Battery physics model | EE (Mohanad) / SE | SOC update, efficiency, 5–95 % envelope | dispatch → SOC trajectory |
| B6 AI optimisation engine | SE (Yacine) | Three-stage cap search minimising the SEC bill | B4,B5 → dispatch schedule |
| B7 Billing & verification | SE (Yacine) | Energy + fixed charge, 7 constraint checks | B6 → `scenario_comparison.csv`, `results_summary.json` |
| B8 Electrical validation | EE (Mohanad) | Voltage stability ±20 %, power-flow check | `hourly_dispatch_ai.csv` → pass/fail |
| B9 Web dashboard | SE (Rida) | Advisory UI: KPI cards, 24-h chart, comparison table | `hourly_dispatch_ai.csv`, `results_summary.json` → operator view |

---

## 5. Interface contract with the dashboard (Rida)

**Storage: local files in the repository. No cloud, no database, no network calls.**

### `outputs/hourly_dispatch_ai.csv` — 24 rows + header

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `Hour` | string | `HH:00` | Local Riyadh hour |
| `Load_kW` | float | kW | Facility demand |
| `Solar_PV_kW` | float | kW | PV generation |
| `Battery_kW_pos_discharge` | float | kW | **+ = discharge, − = charge** |
| `SOC_pct` | float | % | Battery state of charge (5–95) |
| `Grid_Import_kW` | float | kW | Grid draw under AI control |
| `Tariff_SAR_kWh` | float | SAR/kWh | Marginal energy rate |
| `RuleBased_Grid_kW` | float | kW | Grid draw under Rule-Based, for comparison |
| `Baseline_Grid_kW` | float | kW | Grid draw with no PV/battery |

### `outputs/scenario_comparison.csv` — 3 rows + header
`Scenario`, `Energy_Cost_SAR`, `Demand_Charge_SAR`, `Total_Bill_SAR`, `Peak_Grid_kW`,
`Grid_Import_kWh`, `Bill_Saving_vs_RuleBased_SAR`, `Peak_Reduction_vs_RuleBased_kW`

### `outputs/results_summary.json`
Nested object: `scenarios.{baseline|rule_based|ai_digital_twin}` each with `energy_cost`,
`demand_charge`, `total_bill`, `peak_grid_kw`, `grid_import_kwh`, `breaker_amps`,
`breaker_bracket`, `fixed_sar_month`; plus `runtime_seconds`, `ai_cap_offpeak_kw`,
`ai_cap_peak_hours_kw`, `solar_curtailed_kwh`, `supply_voltage_v`, `power_factor`,
and `verification` (7 boolean flags).

### `data/microgrid_24h_dataset.csv` — 24 rows + header
`Hour`, `Facility_Load_kW` (kW), `PV_Norm_Factor` (0–1), `SEC_Industrial_SAR_kWh` (SAR/kWh),
`SEC_Commercial_Marginal_SAR_kWh` (SAR/kWh), `PVGIS_AC_W_per_kWp` (W/kWp),
`Cell_Temp_C` (°C), `Ambient_Temp_C` (°C), `UCI_Raw_Plant_kW` (kW).

**Encoding:** UTF-8 throughout. **CSV:** RFC 4180 via the standard `csv` module.
**JSON:** RFC 8259 via the standard `json` module.

---

## 6. Error handling

| Failure mode | How the code responds |
|---|---|
| Source file missing | `open()` raises `FileNotFoundError` immediately with the full path — fails loudly at startup, never silently produces wrong numbers |
| Malformed / non-numeric row | Wrapped in `try/except (ValueError, KeyError, IndexError)` → that row is skipped, the rest of the series is still processed |
| Byte-order mark in source | Every read uses `encoding="utf-8-sig"` |
| Unexpected character | `errors="replace"` prevents a crash on a single bad byte |
| Wrong number of rows | `assert len(load) == 24` — the simulation refuses to run on a malformed dataset |
| Battery would exceed limits | Hard clamp every hour: `energy = min(max(energy, MIN_ENERGY), MAX_ENERGY)`, plus per-step limits on charge/discharge before the clamp |
| Grid import would go negative | `max(0.0, …)`; the surplus is recorded separately as curtailment so the energy balance still closes |
| Infeasible optimiser target | `feasible = False` propagates; that candidate is rejected and never dispatched |
| Division by zero on empty data | Guarded with `or 1.0` fallbacks on peak normalisation |

**Verification suite (7 automated checks, all PASS):** energy balance closes, SOC ≥ 5 %,
SOC ≤ 95 %, load 100 % served, runtime < 10 s, AI beats Rule-Based on bill, AI beats
Rule-Based on peak.

---

## 7. Test environment and procedure

### Environment
| Item | Value |
|---|---|
| Machine | Apple MacBook Air |
| CPU | Apple M2, 8 cores (4 performance + 4 efficiency), arm64 |
| RAM | 8 GB |
| OS | macOS 27.2.1 (build 26B131) |
| Python | 3.9.6 (`/usr/bin/python3`, system interpreter) |
| Git | 2.54.0 (Apple Git-157) |
| Editor | Visual Studio Code **[CONFIRM version]** |
| Timing method | `time.perf_counter()`, monotonic high-resolution clock |

### Reproducible procedure
1. Clone the repository and `cd` into it. No installation step — standard library only.
2. `python3 scripts/01_build_dataset.py` — rebuilds `microgrid_24h_dataset.csv` from the raw sources. Confirm it prints peak cell temp 72.1 °C and load peak 282.0 kW at 09:00.
3. `python3 scripts/02_simulate_ems.py` — runs the three scenarios. Confirm "ALL CHECKS PASSED" and the comparison table.
4. `python3 scripts/03_benchmark.py 30` — runs 30 timed trials after one untimed warm-up; writes every trial to `outputs/benchmark_30_trials.csv`.
5. `TARIFF=commercial python3 scripts/02_simulate_ems.py` — repeats under the commercial tariff.

Every run is deterministic: no random seed, no network access, no wall-clock dependency.
Re-running produces byte-identical outputs.

### Execution-time results (n = 30)

| Statistic | Value |
|---|---|
| **Mean** | **7.2 ms** |
| **Standard deviation** | **± 0.2 ms** |
| Median | 7.1 ms |
| Minimum | 7.0 ms |
| Maximum | 8.0 ms |
| Spread (max − min) | 1.0 ms |
| Requirement | < 10 000 ms |
| **Result** | **PASS — ~1,385× faster than required** |

**Measurement conditions: otherwise idle machine**, one untimed warm-up trial discarded.
Stating the condition matters, because the mean and standard deviation are sensitive to
what else the operating system is doing. This was measured directly rather than assumed:

| Run | Machine condition | Mean ± SD | Min | Max |
|---|---|---|---|---|
| **Reported run** | **idle** | **7.2 ± 0.2 ms** | **7.0** | 8.0 |
| A | busy (concurrent `git clone`) | 12.3 ± 9.9 ms | 7.2 | 55.4 |
| B | busy (load avg ≈ 13 on 8 cores) | 9.1 ± 3.1 ms | 7.3 | 17.8 |
| C | busy (load avg ≈ 13 on 8 cores) | 8.4 ± 2.0 ms | 7.1 | 15.8 |
| D | busy (load avg ≈ 13 on 8 cores) | 14.5 ± 6.3 ms | 7.5 | 30.5 |

**The key observation: the minimum is stable at 7.0–7.5 ms in every run, regardless of
load.** The minimum is therefore the best estimate of the algorithm's true compute time;
the inflated means and standard deviations under load are operating-system scheduling
delay, not algorithmic variation. Even in the worst run observed (max 55.4 ms on a heavily
loaded machine) the result is still **180× inside** the 10-second requirement, so the
requirement is met under any realistic condition.

The benchmark script records the system load average into the CSV so the conditions of any
future run are preserved alongside its timings.

Determinism confirmed: all 30 trials produced **identical** bill and peak values
(1 distinct value each), in every run above. The *numbers* never change; only the time
taken to compute them. Raw data: `outputs/benchmark_30_trials.csv`.

### Confirmed final numbers (from `results_summary.json`)

| Metric | Baseline | Rule-Based | **AI** |
|---|---|---|---|
| Daily bill (SAR) | 773.42 | 486.89 | **462.90** |
| Peak grid (kW) | 282.0 | 203.9 | **121.5** |
| Breaker (A) | 456 | 330 | **196** |
| SEC fixed band (SAR/month) | 900 | 900 | **500** |
| Grid import (kWh/day) | 3232.3 | 1986.5 | **1940.1** |
| Unserved load (kWh) | 0.00 | 0.00 | **0.00** |
| SOC range | — | within 5–95 % | **5.0 % – 95.0 %** |
| Annual saving vs Rule-Based | — | — | **8,756 SAR/year** |

### Sources of error and uncertainty

1. **OS scheduling jitter — measured, not assumed.** The ±0.2 ms spread on an idle machine is caused by macOS process scheduling and CPU frequency scaling, not by the algorithm, which is fully deterministic. This was confirmed by deliberately re-running the benchmark on a loaded machine: the mean rose to 8.4–14.5 ms and one outlier trial reached 55.4 ms, **while the minimum stayed at 7.0–7.5 ms throughout and the computed results never changed at all**. Execution time is therefore a property of the test machine's current load as much as of the code, and any quoted mean must state the machine condition. The requirement is met with at least 180× margin even in the worst case observed.
2. **Hourly time resolution** — the model resolves 1-hour steps. Sub-hourly load spikes shorter than an hour are averaged out, so the true instantaneous peak could exceed the modelled 121.5 kW. A real deployment would need 15-minute or 1-minute resolution for breaker sizing.
3. **Perfect-forecast assumption** — the optimiser is given the exact 24-hour load and solar profile in advance. A real deployment uses forecasts with error, so field savings would be lower. This is the standard "perfect foresight" upper bound used in EMS literature.
4. **Representative-day aggregation** — PV is the summer mean of 2022–2023 and load is the weekday mean across the year. A single representative day cannot capture seasonal extremes or atypical production days.
5. **PV model approximation** — the NOCT cell-temperature model is a first-order approximation; it ignores wind cooling, soiling accumulation, spectral effects and panel degradation. Fixed 14 % system losses are assumed.
6. **Power-factor assumption for breaker sizing** — 0.893 is the measured mean lagging PF at peak production hours. Instantaneous PF varies (10th percentile 81.8 %), which would raise the required current.
7. **Tariff model scope** — VAT, metering and connection fees are excluded; only the published energy and fixed tariffs are modelled.

---

## 8. Code risk, privacy, and sustainability

### Worst credible failure
**A corrupted or silently wrong tariff table producing a wrong operating decision.** If the
fixed-charge band boundaries or the energy rate were wrong, the optimiser would target the
wrong peak cap, and the plant could contract the wrong breaker size — a real financial loss.

**How the code guards against it:** all tariff values are declared as named module-level
constants with the official source documented in comments beside them, never hard-coded
inline or read from an editable file at runtime. Any change is therefore visible in a code
review and in the Git history. The billing function is exercised by three independent
scenarios on every run, and the verification suite asserts the expected ordering
(baseline > rule-based > AI); a corrupted tariff that inverted the economics would break
those assertions and the run would report FAIL.

**Second risk: corrupted input data.** Guarded by the per-row `try/except`, the
`assert len(load) == 24` row-count check, and the energy-balance check that must close to
within 0.5 kW every hour.

**Historical evidence that this works:** two genuine tariff errors were caught during
development (see §10, problems 2 and 3) precisely because the results were cross-checked
against the published schedule and the verification suite.

### Privacy and data protection
- **No personal data of any kind is collected, processed or stored.** The system handles only aggregate industrial electricity measurements (kW, kWh), satellite irradiance, and public tariff rates.
- The UCI dataset is a published, anonymised, open research dataset of an industrial facility — it contains no individuals, no identifiers, no customer records.
- PVGIS data is public satellite-derived environmental data.
- **No authentication, no user accounts, no logging of user activity, no cookies, no telemetry.**
- All data is stored as plain files in the project directory. Deleting the folder deletes everything; there is no cloud copy, database or external service.
- The code makes **no network calls at runtime**.

### Computational sustainability
The entire 24-hour optimisation completes in **7.2 ms on a consumer laptop** using only the
Python standard library — no GPU, no training phase, no server infrastructure, no cloud
compute. Energy consumption per run is on the order of **10⁻⁵ kWh**, which is negligible
against the ~1,292 kWh/day of grid import it optimises. Because the design is deterministic
and dependency-free, it could run on an embedded controller at the site rather than in a data
centre, and it will not suffer dependency rot.

---

## 9. Tools, standards, and change log

### Tools and exact versions
| Tool | Version | Use |
|---|---|---|
| Python | **3.9.6** | All scripts |
| Git | **2.54.0** (Apple Git-157) | Version control |
| macOS | **27.2.1** (26B131) | Operating system |
| Visual Studio Code | **[CONFIRM]** | Editor |
| GitHub | — | Repository hosting |

**Python modules used — standard library only:** `csv`, `os`, `time`, `json`, `statistics`,
`collections`, `importlib.util`, `sys`, `platform`.
**Deliberately not used:** pandas, numpy, scipy, matplotlib, scikit-learn, or any solver library.

### Standards followed
| Standard | How it was applied |
|---|---|
| **PEP 8** | 4-space indentation, `snake_case` naming, module/function docstrings, constants in `UPPER_CASE`, lines ≤ 99 chars |
| **RFC 4180** | All CSV written through the standard `csv` module with `newline=""` |
| **RFC 8259** | All JSON written through the standard `json` module |
| **UTF-8** | Explicit `encoding="utf-8"` on every write; `utf-8-sig` on reads of BOM-bearing sources |
| **IEC 61850 / IEEE 1547 (conceptual)** | SOC safety envelope and the no-export constraint follow standard DER operating practice |

### Change log since Assignment 2 (Week 8)

**Several things changed, and two were corrections of real errors.** Nothing was changed
cosmetically.

| # | Change | Reason |
|---|---|---|
| 1 | **PV model rewritten** — Assignment 2 used a hard-coded idealised bell curve; the final version computes PV output from the team's actual PVGIS-SARAH3 irradiance export using an NOCT cell-temperature model | The supplied PVGIS export contains **irradiance only, no power column**. Ignoring temperature would have overstated solar yield by ~17.9 % at midday (cell temp reaches 72.1 °C in Riyadh). |
| 2 | **Demand charge removed and replaced** — Assignment 2 assumed a 12 SAR/kW/month peak demand charge. This **does not exist** in the SEC tariff. Replaced with the real *fixed tariff* (التعريفة الثابتة): a step function of breaker capacity in amperes (350/500/700/900 SAR/month) | Verified against the official published SEC tariff schedule. The original assumption was unsupported. |
| 3 | **Commercial tariff corrected** — Assignment 2 treated 0.25/0.35 SAR/kWh as a 12:00–18:00 time-of-day peak. They are in fact **monthly consumption tiers** (≤ 6,000 kWh/month vs above) | Official schedule. Consequence: **the SEC tariff has no time-of-use component at all**, so no hourly price arbitrage is possible — a claim that had to be removed from the report. |
| 4 | **Load data switched to real measurements** — hard-coded load array replaced with the UCI weekday mean, with an interval-END timestamp correction | Real data is defensible; the hard-coded array was not. The real plant peak (281.6 kW) happened to match the assumed 282 kW almost exactly (×1.0014). |
| 5 | **Optimiser upgraded** — from a single binary search on peak cap, to a three-stage search (feasibility + 2-D economic search + dispatch) with a look-ahead charging term | The original greedily over-charged the battery, wasting round-trip efficiency under a flat tariff. The look-ahead fix is worth ~10 SAR/day. |
| 6 | **Battery spec increased 400 → 500 kWh** | The fixed tariff is banded: 500 kWh holds the peak at 196 A (100–199 A band, 500 SAR/month) where 400 kWh holds only 212 A (200–299 A band, 700 SAR/month). Worth an extra ~7,300 SAR/year. Agreed with Mohanad. |
| 7 | **Benchmark script added** (`03_benchmark.py`) | Assignment 2 reported a single timing. The final report requires a statistically meaningful 30-trial measurement. |
| 8 | **Power factor measured, not assumed** — 0.893 derived from the UCI dataset's own lagging-PF column | Needed for breaker sizing; using a guessed value would have put the plant in the wrong tariff band. |

**No libraries were added or removed** — the project has used the Python standard library
only from the start, and still does.

### Effect of the corrections on the headline numbers
The tariff corrections **reduced** the claimed AI advantage from an earlier figure of 11.6 %
to the correct **4.9 %** against Rule-Based. This is reported honestly; the earlier figure
rested on a demand charge that does not exist.

---

## 10. Technical problems encountered

### Problem 1 — PVGIS export contained no electrical power column
- **What:** The simulation expected a `P` (power) column, as PVGIS produces when "PV power" is requested. The team's export had only `Gb(i)`, `Gd(i)`, `Gr(i)`, `H_sun`, `T2m`, `WS10m` — irradiance and weather, no power.
- **Root cause:** The export was generated with the radiation option rather than the PV-performance option. Found by inspecting the file header rather than assuming the schema.
- **Fix:** Implemented the conversion in `load_pvgis_profile()`: plane-of-array irradiance $G = G_b + G_d + G_r$, cell temperature by the NOCT model $T_c = T_{2m} + \frac{45-20}{800}G$, then $P = (G/1000)(1 + \gamma(T_c - 25))$ with $\gamma = -0.38\%/°C$, finally 14 % system losses.
- **Impact:** Turned a blocker into the project's strongest technical finding — at midday the cell reaches **72.1 °C**, costing **17.9 %** of rated output. Had the raw irradiance been used directly, solar yield would have been overstated by nearly a fifth and every downstream number would have been wrong.

### Problem 2 — The assumed peak demand charge does not exist
- **What:** The Assignment 2 model priced peak demand at 12 SAR/kW/month. This produced a large and impressive AI advantage.
- **Root cause:** Checking the figure against the official SEC published tariff showed no such charge anywhere in the schedule. The real fixed component (التعريفة الثابتة) is billed on **breaker capacity in amperes**, as a four-band step function, not per measured kW.
- **Fix:** Rewrote `billing()` entirely: added `required_breaker_amps()` (three-phase conversion at 400 V using the PF measured from the UCI data) and `fixed_charge_sar_month()` implementing the four bands.
- **Impact:** **Changed the headline result.** The AI advantage over Rule-Based fell from 11.6 % to 4.9 %. It also changed the *nature* of the argument: peak reduction now pays only when it crosses a band boundary, which is what justified the 500 kWh battery. Reporting the smaller, correct figure was preferred over an impressive but unsupported one.

### Problem 3 — UCI timestamps are interval-END, causing an hour shift
- **What:** The first aggregated load profile had an implausible shape — the night baseline hour was higher than the following hour, and the shift ramp was smeared across the wrong hours.
- **Root cause:** UCI timestamps mark the **end** of each 15-minute interval (`00:15` = energy consumed during 00:00–00:15). Bucketing by the stamp's hour put only three intervals in hour 0 and four in every other hour, shifting the whole profile.
- **Fix:** Subtract 15 minutes before taking the hour: `hour = ((hh*60 + mm) - 15) // 60 % 24`.
- **Impact:** Corrected the daily energy total and sharpened the profile. It also revealed the plant's real **12:00 lunch shutdown** (load drops to 32 kW) — which the AI then exploits to recharge for free while solar is at maximum, and which became a central argument for why a fixed-clock controller cannot compete.

### Problem 4 — Optimiser wasted energy by over-charging
- **What:** The first optimiser cut peak demand well but produced a *higher* total bill than expected, importing 2,310 kWh/day against the rule-based controller's 2,082.
- **Root cause:** It charged the battery opportunistically in every cheap hour up to the cap, regardless of whether that energy would ever be needed. Under a flat tariff there is no arbitrage, so every unnecessary cycle simply burned 8 % round-trip efficiency.
- **Fix:** Added the look-ahead shortfall term $\sigma_t = \omega_t/\eta_{dis} - (E_t - E_{min})$, so the controller buys only the energy it will actually discharge later.
- **Impact:** Grid import fell to 1,940 kWh/day and the bill saving rose from 0.5 % to the final figure — roughly **10 SAR/day** recovered from a single modelling term.

---

## 11. Week-by-week log (Weeks 9–12)

> **[CONFIRM — adjust dates and detail to match what you actually did]**
> Draft reconstructed from the development history:

| Week | Activity | Outcome |
|---|---|---|
| **9** | Acquired and validated the three data sources; built `01_build_dataset.py`; resolved the PVGIS no-power-column problem and implemented the NOCT temperature model | `microgrid_24h_dataset.csv` produced and locked for the team |
| **10** | Built `02_simulate_ems.py`: battery physics, three control strategies, first billing model; found and fixed the UCI interval-END timestamp bug | Three scenarios running end to end |
| **11** | Verified the tariff against the official SEC schedule, found and corrected the demand-charge and time-of-use errors; rewrote the billing model; upgraded the optimiser with look-ahead charging; ran the battery-sizing sensitivity that led to the 500 kWh spec | Corrected headline numbers; 500 kWh spec agreed with Mohanad |
| **12** | Added `03_benchmark.py` and ran the 30-trial timing test; set up the Git repository with README and documentation; produced the interface contract and handed the dispatch file to Mohanad and Rida | Repository ready; all deliverables handed over |

**Delays:** the tariff correction in Week 11 required reworking the billing model and
regenerating every result and document. It was absorbed within the week and did not delay
the handover. **[CONFIRM]**

---

## 12. Risk status

| Risk (from the plan) | Did it occur? | Response | Lesson |
|---|---|---|---|
| Execution time exceeds 10 s | **No** | Kept the design dependency-free and hand-coded; measured at 7.2 ms, ~1,385× inside budget | Choosing the standard library over heavyweight frameworks removed this risk entirely rather than managing it |
| Tariff accuracy | **Yes — two real errors found** | Verified every rate against the official published SEC schedule; rewrote the billing model; reported the corrected, lower saving | Never carry an assumption into a financial model without checking it against the primary source. The error was found only because the number was checked, not because anything failed |
| CSV compatibility with the dashboard | **No** | Published an explicit column/type/unit contract in advance (§5) and kept column names stable | Agreeing the interface before writing the consumer avoided rework on both sides |
| Source data not matching assumptions | **Yes** | PVGIS lacked a power column; UCI timestamps were interval-END. Both found by inspecting the files rather than trusting the expected schema | Always inspect the real file header and a few rows before writing the parser |

---

## 13. Costs

**Total cost of this workstream: 0.00 SAR.**

| Item | Licence | Cost |
|---|---|---|
| Python 3.9.6 | PSF Licence (free, open source) | 0.00 SAR |
| Git 2.54.0 | GPLv2 (free, open source) | 0.00 SAR |
| GitHub (public repository) | Free tier | 0.00 SAR |
| Visual Studio Code | MIT Licence (free) | 0.00 SAR |
| PVGIS data | European Commission, free public access | 0.00 SAR |
| UCI dataset | UCI ML Repository, free for research | 0.00 SAR |

Confirmed as of **11 December 2026**. No paid libraries, no cloud compute, no subscriptions.

---

## 14. AI tools disclosure

See `docs/AI_tools_disclosure.md` for the full statement. Summary:

**Claude (Anthropic)** was used as a coding and drafting assistant for:
- Writing and debugging the three Python scripts
- Deriving the PV temperature-derating model from the irradiance export
- Identifying the two tariff errors described in §10
- Drafting the report sections of this workstream

**How the output was verified manually:**
- Every numerical result comes from executing the scripts on the real source data — no figure was taken from the assistant's text
- The tariff values were checked line by line against the official SEC published schedule
- The energy balance is verified programmatically every hour (must close to within 0.5 kW)
- Determinism was confirmed by 30 repeated runs producing identical output
- The power factor was derived from the dataset rather than accepted as an assumption
- Source data files are unmodified as downloaded, and all results are reproducible by anyone cloning the repository

**Important terminology note for the report:** our "AI Optimization" concept is a
**deterministic mathematical optimiser with look-ahead**, not machine learning. It contains no
trained model, no neural network and no training data. It should be described as
*optimisation-based decision support* or *model-predictive control*, **not** as machine
learning.

---

## 15. Official references

| Ref | Source | Link |
|---|---|---|
| [S1] | European Commission, Photovoltaic Geographical Information System (PVGIS), PVGIS-SARAH3 database | https://re.jrc.ec.europa.eu/pvg_tools/en/ |
| [S2] | UCI Machine Learning Repository — *Steel Industry Energy Consumption* dataset | https://archive.ics.uci.edu/dataset/851/steel+industry+energy+consumption |
| [S3] | Saudi Electricity Company — published electricity service tariff | https://www.se.com.sa/en/customers/rates-and-tariffs |
| [S4] | Python Software Foundation — Python 3 Standard Library documentation | https://docs.python.org/3/library/ |
| [S5] | PEP 8 — Style Guide for Python Code | https://peps.python.org/pep-0008/ |
| [S6] | RFC 4180 — Common Format and MIME Type for CSV Files | https://www.rfc-editor.org/rfc/rfc4180 |
| [S7] | RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format | https://www.rfc-editor.org/rfc/rfc8259 |

No YouTube, blog, Wikipedia, or AI-conversation sources were used.

### Abbreviations
| Abbr. | Meaning |
|---|---|
| EMS | Energy Management System |
| BESS | Battery Energy Storage System |
| SOC | State of Charge |
| PV | Photovoltaic |
| kWp | Kilowatt-peak (PV rated output at STC) |
| NOCT | Nominal Operating Cell Temperature |
| STC | Standard Test Conditions (1000 W/m², 25 °C) |
| POA | Plane of Array (irradiance on the tilted panel) |
| PF | Power Factor |
| SEC | Saudi Electricity Company |
| C-rate | Battery charge/discharge rate relative to capacity (0.5C = full in 2 h) |
| SAR | Saudi Riyal |
| halala | 1/100 of a Saudi Riyal |

---

## 16. Limitations and future work

> Note on quoting the timing figure: always quote it with its condition — "7.2 ± 0.2 ms on an
> otherwise idle machine (n = 30)". A reader who re-runs the benchmark on a busy laptop will
> legitimately get a higher mean, and the report should already account for that.

### Two most important current limitations
1. **Perfect-forecast assumption.** The optimiser receives the exact 24-hour load and solar profile in advance. A real deployment must work from forecasts, which carry error — so real-world savings would be lower than the figures reported here. This is an upper bound, and should be stated as such in the report.
2. **One-hour time resolution on a single representative day.** Sub-hourly demand spikes are averaged away, so the true instantaneous peak may exceed the modelled 121.5 kW — which matters because breaker sizing (and therefore the entire fixed-charge saving) depends on the instantaneous maximum. The model also covers one representative summer day, not seasonal variation.

### Two specific future improvements
1. **Add a load and solar forecasting layer** (e.g. a short-horizon statistical or ML forecaster trained on the plant's own history) feeding a rolling model-predictive controller that re-optimises every 15 minutes on live meter data, instead of solving one perfect-foresight day. This would turn the current upper-bound study into a deployable controller and let the report quantify the cost of forecast error.
2. **Add battery degradation cost to the objective function.** The optimiser currently treats cycling as free, so it may cycle more than is economically optimal over the battery's life. Adding a per-kWh-throughput degradation term would produce a dispatch that balances today's bill against battery replacement cost — and would likely change the recommended capacity.

### On cross-discipline collaboration (SE × EE)
Working across software and electrical engineering, the single biggest lesson was that **the
interface has to be agreed before either side builds**. Defining the exact CSV columns, units
and sign conventions up front (+ = discharge, − = charge) meant Mohanad could run his voltage
check without a single round of rework. The place it went wrong was the opposite case: the
tariff was an *electrical/commercial* domain assumption that I accepted into a *software*
model without verifying it at the source, and it survived two weeks before being caught.

**If I did the project again,** I would validate every domain assumption against its primary
source in Week 1 — before writing any code that depends on it — rather than building first and
checking later. Finding the tariff error in Week 11 meant regenerating every result, every
chart and every document. Finding it in Week 1 would have cost an hour.
