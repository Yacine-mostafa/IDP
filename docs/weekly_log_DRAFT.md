# Week 9–12 Log — what I found, and what I still need from you

## The week mapping we agreed earlier was wrong — your own Assignment 2 proves it

You confirmed W9 = 16–22 Nov. Your Assignment 2 PDF contradicts that:

- It is headed **"Week 8 Stage Gate"** and dated **2 December 2026**
- Its architecture section schedules the dashboard for **"Weeks 9–12"**
- Its risk register is titled **"Weeks 9–13 Implementation"**
- It mentions a **"Week 13 defence"**

So Weeks 9–12 come **after** 2 December, not before it. Under the mapping we agreed, Week 9
would have ended three weeks *before* Assignment 2 was submitted, and the log would have been
backdated into a period where the project had not reached its Week 8 gate.

**Corrected basis:** Weeks 9–12 = the implementation phase, roughly **2–13 December 2026**.
The report now uses week numbers without hard calendar dates, which is the safe choice while
the course numbering and the submission dates disagree.

---

## What I recovered from Assignment 2 (no longer blank)

| Item | Value |
|---|---|
| Full name | **Yacine Mostafa Elarbi Elkekli** |
| Student number | **230504607** |
| Discipline / role | SE — Software & Data Lead (Dataset Pipeline, PV Thermal Modelling, Deterministic Optimiser) |
| Institution | Istanbul Atlas University |
| Instructor | Prof. Dr. Naim Mahmood Musleh Ajlouni |
| Teammates | Mohanad Abdelrahman Abdelrahim Abdelrahman (230507522, EE) · Ridha Alfathi Mohammed Alfallani (230504553, SE) |

Check the surname spelling — Assignment 2 has **Elkekli**, your Git config has *Elkeikeli*.

---

## The changelog needed correcting too

My earlier draft claimed the tariff correction, the PV thermal model and the 500 kWh sizing
were changes made since Assignment 2. **They were not** — Assignment 2 already contains all of
them, along with the headline results (−4.9 %, −40.4 %, 8,756 SAR/year, cap 121.48 kW) and a
7.4 ms runtime. Claiming them as new would have been contradicted by a document the course
already holds.

The changelog in the report package now lists only what actually changed: the dashboard moving
from the planned Streamlit + Plotly to a single HTML file with Chart.js, the single timing
reading becoming a 30-trial benchmark, two new scripts, the public repository, and the tariff
defect found inside the dashboard's embedded JavaScript.

---

## The log as it stands

| Week | Status | Content |
|---|---|---|
| **9** | ✅ anchored | Assignment 2 (Week 8 Stage Gate) completed and submitted 2 Dec. CSV/JSON schemas frozen as the integration-risk mitigation. |
| **10** | ❓ **needs you** | No dated artefact exists. |
| **11** | ❓ **needs you** | Assignment 2 committed to end-to-end integration tests by Week 11 — did that happen, or slip? |
| **12** | ✅ anchored | Final implementation, 30-trial benchmark, figures, public repository, dashboard correction. All committed 11 Dec. |

---

## What I need from you

**Weeks 10 and 11 — roughly 3–10 December.** There is no dated evidence on this machine for
that period. Tell me what happened, even roughly: meetings, what you wrote, what you tried
that failed, what you were waiting on, whether other coursework took the time.

I will not invent it. If those days were genuinely thin, the right move is to say so with the
reason — a log that records a delay and explains it is ordinary engineering practice, and it
is far safer than a smooth narrative with nothing behind it.
