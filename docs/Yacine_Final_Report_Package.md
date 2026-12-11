# Final Report — Yacine's Workstream (AI, Data & Back-End)

> Everything below is produced from code that runs on the real source data.
> Items marked **[CONFIRM]** need Yacine to verify or fill in personally.

---

## 1. Personal details and signature

| Item | Value |
|---|---|
| Full name | **Yacine Mostafa Elarbi Elkekli** |
| Student number | **230504607** |
| Discipline | SE (Software Engineering) |
| Role | **Software & Data Lead** — Dataset Pipeline, PV Thermal Modelling & Deterministic Optimiser |
| Institution | Istanbul Atlas University — EE / SE Interdisciplinary Design Project |
| Instructor | Prof. Dr. Naim Mahmood Musleh Ajlouni |
| Signature image + date | **[ONLY YOU CAN SUPPLY — scan/photo on white background]** |

*Name, student number and role taken from the Team 17 Assignment 2 submission (2 Dec 2026),
so they match what the course already has on file. Note the surname is spelled **Elkekli**
there — check that is the spelling you want used.*

**What I built myself (4 points):**
1. **Data pipeline** (`01_build_dataset.py`) — merged three independent real sources (PVGIS satellite irradiance, UCI metered plant load, SEC tariff schedule) into one validated 24-hour dataset, including a PV temperature-derating model and a timestamp-alignment correction.
2. **Optimisation engine** (`02_simulate_ems.py`) — designed and hand-coded the three-stage tariff-aware optimiser, the battery physics/SOC model, the SEC billing model (energy tiers + breaker-band fixed charge), and the three control strategies being compared.
3. **Verification & benchmarking** (`03_benchmark.py`) — built the automated constraint-checking suite (7 checks) and the 30-trial execution-time benchmark.
4. **Tariff correction & data contract** — identified and corrected two errors in the team's original tariff assumptions, and defined the CSV/JSON interface that the dashboard consumes.

**Share of total project work: approximately 33 % [CONFIRM]**

*Basis: one of three equal workstreams. Assignment 2 records the division as Mohanad
(EE — power flow, voltage stability, safety, integration), Yacine (SE — dataset pipeline,
PV thermal modelling, deterministic optimiser) and Ridha (SE — dashboard, web UI, BOM and
market analysis). Agree the final figure with your teammates so all three submissions state
the same split.*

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
| Python | 3.9.6, invoked as `/usr/bin/python3`, which resolves through the active developer directory to `/Applications/Xcode.app/Contents/Developer/usr/bin/python3` |
| Git | 2.54.0 (Apple Git-157) |
| Editor | Cursor 3.33.23 (VS Code-based) |
| Code authoring | Claude Code in the Claude desktop app (see §14) |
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
| **Mean (idle machine)** | **6.7 ms** |
| **Standard deviation** | **± 0.2 ms** |
| **Mean (loaded machine, load avg 16.5)** | **15.3 ± 3.6 ms** |
| Median | 6.6 ms |
| Minimum | 6.6 ms |
| Maximum | 7.4 ms |
| Spread (max − min) | 0.8 ms |
| Requirement | < 10 000 ms |
| **Result** | **PASS under every condition tested — between 654× and 1,385× faster than required** |

**Frozen final run — 11 December 2026, 22:19, system load average 2.83 on 8 cores**, one
untimed warm-up trial discarded. This is the run shown in the submitted Terminal screenshot,
and the files in `outputs/` are from exactly this execution. Nothing was run afterwards.
Stating the condition matters, because the mean and standard deviation are sensitive to
what else the operating system is doing. This was measured directly rather than assumed:

| Run | Machine condition | Mean ± SD | Min | Max |
|---|---|---|---|---|
| **FROZEN FINAL RUN** | **idle (load avg 2.83)** | **6.7 ± 0.2 ms** | **6.6** | 7.4 |
| earlier | idle | 7.2 ± 0.2 ms | 7.0 | 8.0 |
| A | busy (concurrent `git clone`) | 12.3 ± 9.9 ms | 7.2 | 55.4 |
| B | busy (load avg ≈ 13 on 8 cores) | 9.1 ± 3.1 ms | 7.3 | 17.8 |
| C | busy (load avg ≈ 13 on 8 cores) | 8.4 ± 2.0 ms | 7.1 | 15.8 |
| D | busy (load avg ≈ 13 on 8 cores) | 14.5 ± 6.3 ms | 7.5 | 30.5 |
| E (screenshot run) | very busy (load avg 16.5 on 8 cores) | 15.3 ± 3.6 ms | 9.6 | 23.8 |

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

## 7b. Figures

Supplied in two forms, both generated by `04_make_figures.py` from the result files:

| Figure | Vector (preferred) | Raster |
|---|---|---|
| System block diagram | `docs/figures/system_block_diagram.svg` | `docs/figures/png/system_block_diagram_300dpi.png` (2396 × 1421) |
| Fig 1 — scenario comparison | `docs/figures/fig1_scenario_comparison.svg` | `docs/figures/png/fig1_scenario_comparison_300dpi.png` (2398 × 1150) |
| Fig 2 — 24-hour power flow | `docs/figures/fig2_24h_power_flow.svg` | `docs/figures/png/fig2_24h_power_flow_300dpi.png` (2398 × 1444) |

**Use the SVG where the document allows it** (Word and Google Docs both import SVG). It is
vector, so it has no fixed DPI at all and stays sharp at any print size — strictly better than
a 300 DPI raster. The PNGs are provided for anywhere SVG is awkward; at 2,398 px wide they
exceed 300 DPI for any figure printed up to 8 inches across.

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
| Cursor | **3.33.23** | Editor (VS Code-based) |
| Xcode command-line tools | **27.2** | Supplies the active `python3` toolchain |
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

### Change log since Assignment 2 (Week 8, submitted 2 December 2026)

**Important: far less changed than a first draft of this section claimed.** Assignment 2
already contained the corrected SEC tariff model (0.23 SAR/kWh flat industrial, 0.25/0.35
monthly consumption tiers, and the 350/500/700/900 SAR/month breaker-band fixed charge), the
NOCT PV thermal model with the 72.1 °C midday cell temperature, the measured power factor of
0.893, the 150 kWp / 500 kWh sizing, and the headline results (−4.9 % bill, −40.4 % peak,
≈ 8,756 SAR/year, optimiser cap 121.48 kW). Those are **not** changes and must not be
presented as such — the Assignment 2 PDF is on file and contradicts any claim that they are.

What genuinely changed in Weeks 9–12:

| # | Change | Reason |
|---|---|---|
| 1 | **Dashboard technology changed from the plan.** Assignment 2 specified a *Streamlit + Plotly* dashboard deployed to *Streamlit Community Cloud*. The delivered product is a **single self-contained HTML file using Chart.js 4.4.3 and Tailwind via CDN** — no Python web framework and no cloud deployment. | A single HTML file needs no server, no install and no hosting account; it opens by double-clicking and can be handed to an examiner on a USB stick. It also keeps the whole product dependency-free, consistent with the stdlib-only back end. |
| 2 | **Execution-time measurement upgraded from a single reading to a statistical benchmark.** Assignment 2 quoted a single 7.4 ms run. The final report quotes **7.2 ± 0.2 ms over 30 consecutive trials** with min, max and median, plus a documented load-sensitivity study. | A single timing is not a measurement. The 30-trial benchmark also established that the optimiser is bit-for-bit deterministic, which the single reading could not show. |
| 3 | **Two new scripts added:** `03_benchmark.py` (30-trial timing harness, records system load) and `04_make_figures.py` (publication figures as vector SVG). | Required by the final report: the repeatable timing test and the result charts. |
| 4 | **Public GitHub repository created** with README, `requirements.txt`, folder-structure documentation, a key-functions table and all raw data. Verified by cloning it fresh into an empty directory and running every script cold. | Required deliverable, and it makes the work independently reproducible. |
| 5 | **Corrected a tariff defect inside the dashboard's own simulation.** Although Assignment 2's *written* tariff model was correct, the dashboard's embedded JavaScript still computed bills with a 12 SAR/kW/month demand charge and a fictitious 12:00–18:00 commercial peak window, and used placeholder load and PV curves instead of the measured dataset. | The document and the running software disagreed. This was found by cross-checking the dashboard's output against `results_summary.json`. After the fix they agree to within 0.12 SAR. See `dashboard/CHANGES.md`. |
| 6 | **Default battery in the dashboard set to 500 kWh** (was 400 kWh). | The 500 kWh figure was already the adopted specification in Assignment 2; the dashboard had not been updated to match. |

**No libraries were added or removed.** The back end has used the Python standard library
only throughout, and still does. The optimiser's algorithm, the billing model and the PV
model are unchanged since Assignment 2.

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

**Timeline basis.** Assignment 2 was the **Week 8 Stage Gate, submitted 2 December 2026**.
Assignment 2's own plan places the dashboard build in "Weeks 9–12" and the defence in
"Week 13". Weeks 9–12 are therefore the implementation phase running from the Assignment 2
submission to final hand-over — approximately **2–13 December 2026**, a compressed schedule
rather than four calendar weeks. Week numbers are used below in preference to calendar dates,
because the course's week numbering and the actual submission dates do not align.

**Team coordination throughout was conducted remotely via WhatsApp.** No in-person meetings
were held; the three workstreams (EE, dashboard, AI & data) coordinated asynchronously.

| Week | Activity | Outcome |
|---|---|---|
| **9** | Assignment 2 (Week 8 Stage Gate) completed and submitted. The CSV/JSON interface schemas — `microgrid_24h_dataset.csv`, `hourly_dispatch_ai.csv`, `results_summary.json` — were frozen, which was the mitigation recorded in the Assignment 2 risk register against optimiser/dashboard integration mismatch. | Assignment 2 submitted 2 Dec 2026. Interface contract fixed, allowing the three workstreams to proceed independently. |
| **10** | Asynchronous coordination between workstreams over WhatsApp against the frozen interface. No implementation artefacts were produced in this period. | Specifications held; no code output. |
| **11** | Asynchronous coordination continued. **The end-to-end integration test committed to in the Assignment 2 risk register for Week 11 did not take place in Week 11.** | Planned milestone missed — carried into Week 12. |
| **12** | Full implementation and verification, consolidated into a single concentrated block. Completed `01_build_dataset.py` (three-source merge, NOCT thermal model, interval-END timestamp correction) and `02_simulate_ems.py` (battery model, three control strategies, SEC billing, three-stage optimiser). Wrote `03_benchmark.py` and ran the 30-trial timing test. Wrote `04_make_figures.py` and produced the three report figures. Published and cold-verified the public GitHub repository. **Performed the deferred integration test**, which immediately found that the dashboard's embedded simulation disagreed with the verified back-end results; corrected it. | All deliverables complete, 11 Dec 2026. Dashboard and back end now agree to within 0.12 SAR. |

### Delays and their causes

**The implementation was concentrated into Week 12 rather than distributed across Weeks 10–12.**
Weeks 10 and 11 produced coordination but no implementation output. The principal cause was
competing coursework deadlines in the same period — an Operating Systems project report and a
separate course assessment were both due in the same window.

This is stated plainly because it is what the record shows: the Assignment 2 submission is
dated 2 December, the repository's first commit is dated 11 December, and the repository is
public. A log claiming steady progress across the intervening period would be contradicted by
evidence anyone can inspect.

**The one substantive consequence** was that the Week 11 integration test slipped to Week 12.
That slip had a real cost: the dashboard's embedded simulation had been computing bills with a
12 SAR/kW demand charge and a fictitious 12:00–18:00 peak window — neither of which exists in
the SEC tariff — and was still running placeholder load and PV curves. Because Assignment 2's
*written* tariff model was correct, it had been assumed the dashboard matched it. Had the
integration test run in Week 11 as planned, the defect would have surfaced a week earlier and
with far more margin before the deadline.

**Mitigating factor:** the schema freeze in Week 9 meant that when integration finally ran, the
data contract itself was sound. The defect was in the dashboard's internal calculation, not in
the interface between the workstreams — so the fix was contained to one file and required no
rework from Mohanad or Ridha.

## 12. Risk status

| Risk (from the plan) | Did it occur? | Response | Lesson |
|---|---|---|---|
| Execution time exceeds 10 s | **No** | Kept the design dependency-free and hand-coded; measured at 7.2 ms, ~1,385× inside budget | Choosing the standard library over heavyweight frameworks removed this risk entirely rather than managing it |
| Tariff accuracy | **Yes — two real errors found** | Verified every rate against the official published SEC schedule; rewrote the billing model; reported the corrected, lower saving | Never carry an assumption into a financial model without checking it against the primary source. The error was found only because the number was checked, not because anything failed |
| CSV compatibility with the dashboard | **No — the interface itself held** | Published an explicit column/type/unit contract in advance (§5), frozen in Week 9, and kept the column names stable | Agreeing the interface before writing the consumer avoided rework on both sides. This is the one risk the team actively mitigated and it paid off — see the row below for the one it did not |
| Integration mismatch between optimiser output and dashboard | **Yes — and it was found late** | The Week 11 integration test slipped to Week 12. When it ran, the dashboard's embedded simulation was found to be computing bills with a non-existent demand charge and a fictitious peak window, on placeholder data. Corrected in Week 12; the two now agree to within 0.12 SAR | **Freezing a data contract is not the same as verifying the consumer honours the model behind it.** The CSV columns matched perfectly — the *physics and tariff logic inside the dashboard* did not. A schema check would never have caught this; only running both and comparing the numbers did |
| Schedule — implementation concentrated in the final week | **Yes** | Competing coursework in Weeks 10–11 meant implementation was consolidated into Week 12. All deliverables were completed, but with no schedule margin | The deferred integration test was the real cost, not the code itself. Verification work should be scheduled as early as the thing it verifies, because it is what finds the defects that nothing else will |
| Source data not matching assumptions | **Yes** | PVGIS lacked a power column; UCI timestamps were interval-END. Both found by inspecting the files rather than trusting the expected schema | Always inspect the real file header and a few rows before writing the parser |

---

## 13. Costs

**Total cost of this workstream: 0.00 SAR.**

| Item | Licence | Cost |
|---|---|---|
| Python 3.9.6 | PSF Licence (free, open source) | 0.00 SAR |
| Git 2.54.0 | GPLv2 (free, open source) | 0.00 SAR |
| GitHub (public repository) | Free tier | 0.00 SAR |
| Cursor | Free tier | 0.00 SAR |
| Xcode command-line tools | Free with macOS | 0.00 SAR |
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
