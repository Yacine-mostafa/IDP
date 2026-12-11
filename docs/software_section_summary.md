# Software Section — Technical Summary (for the report)

## Algorithm (02_simulate_ems.py)

**Heuristic grid-cap optimisation — not linear programming.** The objective (daily bill) is
non-convex because the SEC fixed charge is a *step function* of breaker amperes, so an LP
solver cannot be applied directly. The dispatch is instead parameterised by a grid-import cap
and solved in three stages: (A) binary search, 60 iterations, for the lowest uniform cap the
battery can physically sustain across 24 h without breaching the 5 % SOC floor; (B) a
coarse-to-fine 2-D search (4 rounds × 33 × 33 grid points) over a two-level cap, keeping the
pair that minimises the true bill; (C) re-dispatch of the winning caps using a greedy rule
with a **look-ahead term** that pre-charges only the energy shortfall actually required later,
so no round-trip efficiency is wasted. Deterministic — no randomness, no trained model.

## Data flow

`01_build_dataset.py` reads the three raw sources (PVGIS irradiance CSV, UCI 15-min meter CSV,
SEC tariff constants) and writes **`data/microgrid_24h_dataset.csv`** (24 rows, UTF-8,
RFC 4180). `02_simulate_ems.py` reads that file and writes three outputs:
**`outputs/scenario_comparison.csv`** (3 rows), **`outputs/hourly_dispatch_ai.csv`** (24 rows,
the dashboard's input), and **`outputs/results_summary.json`** (RFC 8259, per-scenario bill,
peak kW, breaker amps, fixed band, plus 7 verification flags). The dashboard consumes these
two files; `01_build_dataset.py` additionally prints the same 24-hour load and PV profiles as
**paste-ready JavaScript arrays** (`BASE_LOAD_KW`, `RIYADH_PV_NORM`) which are embedded
directly in the dashboard HTML. All interfaces are plain local files — no database, no network.

## AI tools disclosure

**Claude (Anthropic), via Claude Code**, was used as a coding and drafting assistant: writing
and debugging the four Python scripts, deriving the NOCT PV temperature-derating model from
the irradiance-only PVGIS export, and drafting this workstream's report sections. **No other
AI tool was used.**

Manual verification: every number in the report is produced by executing the scripts on the
real source data — none is taken from the assistant's text. Tariff values were checked line by
line against the official SEC published schedule, which is how two errors were caught. The
hourly energy balance is asserted programmatically (must close within 0.5 kW), 7 constraint
checks run on every execution, and determinism was confirmed by 30 repeated runs producing
identical results. The power factor (0.893) was derived from the dataset rather than assumed.
