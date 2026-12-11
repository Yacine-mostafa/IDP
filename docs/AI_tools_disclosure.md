# Academic Integrity Disclosure — Yasin (AI & Data workstream)

## Python version and libraries

**Python 3 (system interpreter, macOS). Standard library ONLY — no third-party packages.**
No `pip install` is required to reproduce the results.

| Module | Standard library? | Used for |
|---|---|---|
| `csv` | Yes (built-in) | Reading the PVGIS / UCI source files, writing result tables |
| `os` | Yes (built-in) | File paths, environment-variable overrides |
| `time` | Yes (built-in) | `perf_counter()` execution-time measurement |
| `json` | Yes (built-in) | Writing `results_summary.json` |
| `statistics` | Yes (built-in) | Hourly means of the PVGIS and UCI series |
| `collections` | Yes (built-in) | `defaultdict` for hourly grouping |

**Explicitly NOT used:** pandas, NumPy, SciPy, scikit-learn, TensorFlow, PyTorch, Matplotlib,
or any other external library. The optimiser is hand-written (binary search + coarse-to-fine
two-dimensional search), not a library solver.

## Note on the term "AI" in this project

The "AI Optimization" concept is a **deterministic mathematical optimiser with look-ahead**,
not a machine-learning model. It contains no trained weights, no neural network and no
training data. It is correctly described as *optimisation-based decision support* or
*model-predictive control*. We should not describe it as machine learning in the report.

## Generative AI assistance

**Claude (Anthropic) was used as a coding and drafting assistant** for this workstream:
- Writing and debugging `01_build_dataset.py` and `02_simulate_ems.py`
- Deriving the PV temperature-derating model from the PVGIS irradiance export
- Identifying and correcting two errors in our original tariff assumptions
  (the non-existent 12 SAR/kW/month demand charge, and treating the commercial
  25/35 halala brackets as time-of-day peak hours rather than monthly consumption tiers)
- Drafting this section of the report

All numerical results were produced by executing the scripts on the real source datasets;
no figures were generated or estimated by the AI assistant. The source data files
(PVGIS-SARAH3 and UCI Steel Industry) are unmodified as downloaded, and all outputs are
reproducible by running the two scripts.
