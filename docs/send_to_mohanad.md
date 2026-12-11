Mohanad, my part is done. Everything below.

**Repo (public, works for anyone):**
https://github.com/Yacine-mostafa/IDP

Tested by cloning it fresh into an empty folder and running all three scripts cold — all checks passed.

**Full handover doc** with everything you asked for (maths, block diagram, integration contract with Ridha, error handling, tools + versions, changelog, technical problems, test environment, risks, costs, AI disclosure, references, limitations):
`docs/Yacine_Final_Report_Package.md`

**Final numbers (500 kWh BESS + 150 kWp PV, SEC industrial):**
- Grid only: 773.42 SAR/day — 282.0 kW — 456 A
- Rule-Based: 486.89 SAR/day — 203.9 kW — 330 A
- AI: 462.90 SAR/day — 121.5 kW — 196 A
- AI vs Rule-Based: −4.9% bill, −40.4% peak ≈ 8,756 SAR/year
- AI vs Grid-only: −40.1% bill, −56.9% peak
- Load 100% served, SOC stays within 5%–95%, all checks PASS

**30-trial benchmark:**
Execution time depends on how busy the machine is, so it must be quoted with its condition:
- Idle machine: **7.2 ± 0.2 ms**
- Busy machine (load 16.5 on 8 cores): **15.3 ± 3.6 ms**
- Requirement is <10 s → PASS in every case, 654× to 1,385× margin
- The computed results were **identical in every single run** — the code is deterministic

Don't quote a bare number without the condition. If the professor re-runs it on a busy laptop he'll get something different and we'd be defending a figure we can't reproduce.

**Figures** (SVG + high-res PNG): `docs/figures/`
System block diagram, scenario comparison, 24-hour power flow curve.

**3 things we need to agree before submitting:**

1. **Streamlit.** Assignment 2 promised Streamlit + Plotly on Streamlit Community Cloud. What actually exists is a single HTML file with Chart.js. I logged it as a documented technology change, but you should know before you write to Ridha — you've been asking him for app.py and a live URL that don't exist.

2. **Don't call it machine learning.** Assignment 2 correctly says "deterministic optimiser". There's no trained model, no neural net, no training data. If the report says AI/ML and he asks where the training data is, we're stuck.

3. **Every number needs its baseline stated.** 4.9% is vs Rule-Based, 40.1% is vs Grid-only. Don't let them get mixed up.

**Outstanding from me:** signature, and the contribution split — I suggest 33% each, but make sure all three of us submit the same number.
