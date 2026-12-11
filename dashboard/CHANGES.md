# Dashboard corrections — what changed and why

**File:** `dashboard/index.html` (was `Digital Twin Smart Microgrid EMS Dashboard.html`)
**Changed by:** Yacine (AI & Data workstream) · 11 December 2026
**Reason:** the dashboard's built-in simulation disagreed with the verified report numbers.
It used two tariff rules that do not exist in the SEC schedule, and placeholder data.

Stack is unchanged: single HTML file, Chart.js 4.4.3 + Tailwind via CDN. No build step,
no framework, no new dependencies. Open the file in a browser and it runs.

---

## 1. Removed a demand charge that does not exist

```js
// BEFORE — invented 12 SAR/kW/month demand charge
const demandCharge = tariffType === 'industrial' ? peakGrid * (12 / 15) : 0;
```

The SEC schedule has **no per-kW demand charge**. The real fixed component
(التعريفة الثابتة) is billed on **breaker capacity in amperes**, as a four-band step
function: 350 / 500 / 700 / 900 SAR per month for 20–99 / 100–199 / 200–299 / 300+ A.

Now implemented as `requiredBreakerAmps()` + `fixedChargeSarMonth()`, converting peak kW to
service current at 400 V three-phase with the measured power factor of 0.893.

**Why it matters:** peak reduction only saves money when it crosses a band boundary. The old
linear model made every kW of shaving look valuable, which is not how the bill works.

## 2. Removed a time-of-use peak window that does not exist

```js
// BEFORE — treated 0.35 SAR/kWh as a 12:00–18:00 peak period
return (hour >= 12 && hour <= 18) ? 0.35 : 0.25;
```

The commercial 0.25 / 0.35 rates are **monthly consumption tiers** (below / above
6,000 kWh per month), not hours of the day. **The SEC schedule has no time-of-use component
at all**, so there is no hourly price arbitrage on either tariff.

Consequences:
- `getHourlyTariff()` now returns a constant rate for all 24 hours.
- The commercial energy charge is computed with the correct monthly tiering.
- The AI controller's `isPeakTariff` branch — which discharged harder during the fictitious
  peak window — has been removed. Peak shaving is now the only lever, which is correct.
- The "Off-Peak Tariff Arbitrage" advisory card has been retitled and rewritten, since there
  is no arbitrage to describe.

## 3. Replaced placeholder data with the measured dataset

`BASE_LOAD_KW` and `RIYADH_PV_NORM` were smooth illustrative curves. They are now the real
profiles from `data/microgrid_24h_dataset.csv`, produced by `scripts/01_build_dataset.py`
from PVGIS-SARAH3 irradiance and the UCI Steel Industry dataset.

Two real features the placeholder curve hid:
- A **12:00 lunch shutdown** — load drops to 32 kW while solar is at maximum.
- The true peak is at **09:00**, with a second at **19:00 after sunset** — which is why a
  fixed 12:00–17:00 rule-based controller misses it.

## 4. Default battery set to 500 kWh

Was 400 kWh; the team agreed 500 kWh, because it holds the peak at 196 A (100–199 A band,
500 SAR/month) where 400 kWh only reaches 212 A (200–299 A band, 700 SAR/month).

---

## Verification

Dashboard output now agrees with `outputs/results_summary.json`:

| Metric | Python report | Dashboard | Difference |
|---|---|---|---|
| Baseline bill | 773.42 | 773.36 | 0.06 SAR |
| Rule-Based bill | 486.89 | 486.78 | 0.11 SAR |
| AI bill | 462.90 | 462.78 | 0.12 SAR |
| AI peak | 121.5 kW | 121.8 kW | 0.3 kW |
| AI breaker | 196 A | 197 A | 1 A |
| AI fixed charge | 16.67 SAR/day | 16.67 SAR/day | — |
| Grid import | 1,940.1 kWh | 1,940 kWh | — |
| Commercial AI vs Rule | 4.2 % | 4.19 % | — |

The residual differences are expected: the dashboard runs a lighter in-browser optimiser
(single binary search) while the Python engine runs the full three-stage search with
look-ahead charging. Both now use the same data and the same billing model.

The KPI tiles measure savings against **Grid-only** (40.2 % bill, 56.8 % peak), which is the
basis the team agreed for the ≥5 % requirement.

## Not changed

Layout, styling, charts, tab structure, voltage model, CSV export, and all text outside the
tariff descriptions. This was a correctness fix, not a redesign.
