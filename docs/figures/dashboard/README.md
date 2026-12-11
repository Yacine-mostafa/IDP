# Dashboard screenshots

Captured from `dashboard/index.html` served over HTTP (so the page loads the frozen
outputs from `outputs/` rather than its embedded fallback), using headless Chromium
via the DevTools Protocol. Full-page, 1440 px wide for desktop and 390 x 844 for mobile.

Every figure shown was produced by the frozen run of 11 December 2026, 22:19 — the
badge in the top bar reads "Verified Frozen Python Outputs (loaded from outputs/)".

| File | What it shows |
|---|---|
| `tab1_live_digital_twin.png` | KPI cards, 24-hour power flow, SOC and bus-voltage charts, AI advisory panel, telemetry |
| `tab2_feasibility.png` | 3-scenario comparison table with breaker columns, bill and peak bar charts, R1–R6 verification |
| `tab3_decision_matrix.png` | Weighted decision matrix and system architecture |
| `mobile_390x844_above_fold.png` | First screen on a 390 x 844 phone — savings, peak and breaker cards all visible without scrolling |
| `mobile_390x844_full.png` | The whole mobile page |

Reproduce by serving the repository root over HTTP and opening `/dashboard/index.html`.
