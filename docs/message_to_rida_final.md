# Final frozen files for Ridha

Ridha — these are the **final frozen numbers**. Nothing will change after this. Please make
the dashboard show exactly these.

**Repo:** https://github.com/Yacine-mostafa/IDP

**Files to use** (both in `outputs/`):
- `hourly_dispatch_ai.csv` — 24 rows, the dashboard's data
- `results_summary.json` — all KPIs and constants

**The corrected dashboard is already in the repo** at `dashboard/index.html`, with the fixes
explained in `dashboard/CHANGES.md`. I only changed the calculations and the data — your
layout, styling, charts and tabs are untouched.

**JS arrays (verified against the CSV programmatically, 24/24 hours):**

```js
const BASE_LOAD_KW = [32, 21, 18, 17, 17, 17, 17, 21, 248, 282, 271, 274, 32, 251, 272, 268, 272, 199, 193, 204, 179, 50, 39, 38];
const RIYADH_PV_NORM = [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.04, 0.25, 0.51, 0.72, 0.87, 0.98, 1.00, 0.94, 0.83, 0.65, 0.44, 0.21, 0.03, 0.00, 0.00, 0.00, 0.00, 0.00];
```

**Numbers the dashboard must show (SEC industrial, 150 kWp, 500 kWh):**

| Scenario | Bill SAR/day | Peak kW | Breaker |
|---|---|---|---|
| Grid only | 773.42 | 282.0 | 456 A — 900 SAR/mo |
| Rule-Based | 486.89 | 203.9 | 330 A — 900 SAR/mo |
| **AI** | **462.90** | **121.5** | **196 A — 500 SAR/mo** |

- AI vs Grid-only: −40.1 % bill, −56.9 % peak
- AI vs Rule-Based: −4.9 % bill, −40.4 % peak, ≈ 8,756 SAR/year
- Round-trip efficiency: 92.16 %
- SOC stays within 5 % – 95 %

**Three things that were wrong in the dashboard and are now fixed** — worth knowing in case
you have another copy:
1. It charged a 12 SAR/kW/month demand charge. **That does not exist in the SEC tariff.**
2. It treated 0.35 SAR/kWh as a 12:00–18:00 peak rate. Those are **monthly consumption
   tiers**, not hours — the SEC schedule has no time-of-use component at all.
3. The load and PV arrays were placeholder curves, not the real measured data.
