# AI Engine — Inputs & Outputs
**Yasin — AI & Data workstream**

## Paragraph (for the report)

The AI engine is a decision-support layer, not a hardware controller. Each run it reads
five inputs: the 24-hour factory load forecast in kW, taken from real metered steel-plant
data [S2]; hourly Riyadh solar availability as a 0–1 factor, computed from PVGIS-SARAH3
plane-of-array irradiance and ambient temperature [S1]; the official SEC energy rate in SAR/kWh [S3]; the SEC fixed monthly
charge levied on the service breaker capacity [S3]; and the live battery state (state of charge, usable capacity, inverter
rating, 5 % floor / 95 % ceiling, 96 % efficiency). Because the PVGIS export supplies
irradiance rather than electrical power, PV output is derived here using an NOCT
cell-temperature model and a c-Si temperature coefficient of −0.38 %/°C; this is essential
in Riyadh, where the modelled cell temperature reaches **72.1 °C at midday and costs 17.9 %
of rated output**. From these inputs the engine computes the net load for each hour and
searches for the grid-import profile that minimises the **total bill — energy charge plus
the fixed breaker charge** — while serving 100 % of the factory load in every hour and never
breaching the battery's safety limits. A key consequence of the published SEC schedule is
that the fixed charge is a **step function of breaker ampacity, not a linear charge per kW**,
so the optimiser's goal is not to minimise peak demand for its own sake but to land the
plant in the cheapest breaker band it can physically hold. The outputs returned are an
hourly charge/discharge schedule, the recommended grid peak cap and resulting breaker
rating, the projected grid and SOC curves, the forecast bill with the saving against the
rule-based alternative, and a plain-language action for the plant manager.

## Inputs

| Input | Form | Source |
|---|---|---|
| Factory load forecast | 24 × kW | UCI steel plant [S2] |
| Solar availability | 24 × factor 0–1 × kWp | PVGIS-SARAH3 irradiance + temp [S1] |
| SEC energy rate | SAR/kWh | SEC consumption tariff [S3] |
| SEC fixed charge | SAR/month by breaker amperes | SEC fixed tariff [S3] |
| Battery & plant state | SOC %, kWh, kW rating, 5 %/95 %, η 96 % | Digital twin / datasheet |

## Outputs

| Output | Form | Used by |
|---|---|---|
| Battery dispatch schedule | 24 × kW (+ discharge / − charge) | Operator |
| Recommended grid cap + breaker rating | kW, A, tariff band | Operator / electrical design |
| Projected grid import + SOC curves | 24 × kW, 24 × % | Dashboard |
| Forecast bill + saving vs Rule-Based | SAR/day, %, kW | Plant manager |
| Plain-language recommendation + pass/fail checks | Text, flags | Manager / engineer |

## Result (SEC Industrial tariff, 150 kWp PV + 500 kWh BESS)

| Scenario | Energy SAR | Fixed SAR | Bill SAR/day | Peak kW | Breaker | Band |
|---|---|---|---|---|---|---|
| Grid only | 743.42 | 30.00 | **773.42** | **282.0** | 456 A | 300+ → 900 SAR/mo |
| Rule-Based | 456.89 | 30.00 | **486.89** | **203.9** | 330 A | 300+ → 900 SAR/mo |
| **AI Digital Twin** | 446.23 | 16.67 | **462.90** | **121.5** | 196 A | ≤199 A → 500 SAR/mo |

**AI vs Rule-Based: −23.99 SAR/day (−4.9 %), −82.4 kW peak (−40.4 %) ≈ 8,756 SAR/year.**
AI vs grid-only baseline: bill **−40.1 %**, peak **−56.9 %**.
Under the commercial tariff the AI saves 29.55 SAR/day (4.2 %) ≈ 10,785 SAR/year.
Runtime 7.4 ms (< 10 s). All constraint checks pass.

**Where the saving comes from.** Two separate mechanisms, both real:
1. **Energy (10.66 SAR/day)** — the AI captures more surplus solar than the fixed-clock
   controller, cutting grid import from 1,986 to 1,940 kWh/day.
2. **Fixed charge (13.33 SAR/day)** — cutting peak demand from 203.9 kW to 121.5 kW reduces
   the required service breaker from 330 A to 196 A, moving the plant out of the 300 A+
   band (900 SAR/month) into the ≤199 A band (500 SAR/month).

**Why Rule-Based loses:** the real load peaks at 19:00, after sunset, but the rule-based
controller discharges on a fixed 12:00–17:00 clock — so its battery is idle during the
actual peak, and that 203.9 kW forces the larger breaker. The AI also exploits the plant's
real 12:00 lunch shutdown (load 32 kW, solar at its daily maximum) to refill the battery
free of charge before the evening peak. No fixed time rule can do that.

## Sizing basis

The 500 kWh BESS was selected because the SEC fixed tariff is **banded, not linear**.
At 500 kWh the AI holds the peak at 121.5 kW = 196 A, which falls inside the **100–199 A
band (500 SAR/month)**. A 400 kWh battery holds only 131.1 kW = 212 A, landing in the
200–299 A band (700 SAR/month). The extra 100 kWh therefore pays for itself twice over:
it crosses a tariff boundary worth 200 SAR/month and lowers energy cost as well.

---
**Sources:** [S1] PVGIS-SARAH3, 24.550 N / 46.900 E, elev. 576 m, slope 24°, azimuth 4°,
hourly 2022–2023 (17,520 records, irradiance + ambient temperature).
[S2] UCI *Steel Industry Energy Consumption*, 35,040 records @ 15-min, weekday profile,
real hourly peak 281.6 kW (used essentially unscaled, ×1.0014); measured lagging power
factor 89.3 % at peak production hours, used for breaker sizing.
[S3] SEC published "New Electricity Service Tariff": industrial energy 23 halalas/kWh single
rate; commercial 25 halalas up to 6,000 kWh/month and 35 halalas above; fixed tariff for
industrial/commercial/government services 350 / 500 / 700 / 900 SAR/month for breaker bands
20–99 / 100–199 / 200–299 / 300+ A. Breaker sizing at 400 V three-phase, PF 0.893.
