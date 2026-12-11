#!/usr/bin/env python3
"""
Assignment 3 - Step 4: Generate publication figures as SVG (vector = unlimited DPI).

Figures:
  fig1_scenario_comparison.svg  bill + peak, three scenarios, with the SEC breaker bands
  fig2_24h_power_flow.svg       24-hour load / solar / grid / SOC curves under AI control

Reads: outputs/scenario_comparison.csv, outputs/hourly_dispatch_ai.csv
Writes: docs/figures/*.svg
Owner : Yasin (AI & Data). Stdlib only.
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG  = os.path.join(ROOT, "docs", "figures")
os.makedirs(FIG, exist_ok=True)

CSS = """
.ax{stroke:#c9d2e0;stroke-width:1}.axb{stroke:#6b7a90;stroke-width:1.5}
.gl{stroke:#eef2f7;stroke-width:1}
.t{font-family:Helvetica,Arial,sans-serif}
.hd{font-size:17px;font-weight:700;fill:#13233d}
.sb{font-size:11.5px;fill:#5a6b85}
.lb{font-size:11px;fill:#44506b}.lbs{font-size:10px;fill:#6b7a90}
.vl{font-size:11.5px;font-weight:700;fill:#13233d}
.lg{font-size:11px;fill:#44506b}
"""

BLUE, GREY, GREEN = "#1a4d8f", "#9aa7bb", "#1d7a45"
AMBER, SKY, PURPLE = "#d99008", "#3fa7d6", "#7a5bd0"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------- figure 1: scenario bars
def fig1():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "scenario_comparison.csv"))))
    names = ["Grid only\n(no PV, no battery)", "Rule-Based\ncontroller", "AI Digital Twin\n(this work)"]
    bills = [float(r["Total_Bill_SAR"]) for r in rows]
    peaks = [float(r["Peak_Grid_kW"])   for r in rows]
    cols  = [GREY, AMBER, GREEN]

    W, H = 980, 470
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" class="t">' % (W, H, W, H)]
    p.append("<style>%s</style>" % CSS)
    p.append('<rect width="%d" height="%d" fill="#fff"/>' % (W, H))
    p.append('<text x="24" y="30" class="hd">Figure 1 — 24-Hour Scenario Comparison (SEC Industrial Tariff)</text>')
    p.append('<text x="24" y="50" class="sb">150 kWp PV · 500 kWh BESS · daily electricity bill and peak grid demand</text>')

    # --- panel A: bill ---
    ax, ay, aw, ah = 70, 90, 380, 290
    mx = max(bills) * 1.18
    p.append('<text x="%d" y="%d" class="vl">Daily bill (SAR/day)</text>' % (ax, ay - 12))
    for i in range(6):
        y = ay + ah - ah * i / 5
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="gl"/>' % (ax, y, ax + aw, y))
        p.append('<text x="%d" y="%.1f" class="lbs" text-anchor="end">%d</text>' % (ax - 8, y + 4, mx * i / 5))
    p.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="axb"/>' % (ax, ay + ah, ax + aw, ay + ah))
    bw = aw / len(bills) * 0.52
    for i, (v, c) in enumerate(zip(bills, cols)):
        x = ax + aw * (i + 0.5) / len(bills) - bw / 2
        h = ah * v / mx
        p.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="%s"/>' % (x, ay + ah - h, bw, h, c))
        p.append('<text x="%.1f" y="%.1f" class="vl" text-anchor="middle">%.2f</text>' % (x + bw / 2, ay + ah - h - 8, v))
        for j, ln in enumerate(names[i].split("\n")):
            p.append('<text x="%.1f" y="%.1f" class="lbs" text-anchor="middle">%s</text>' % (x + bw / 2, ay + ah + 18 + j * 13, esc(ln)))
    sv = (bills[1] - bills[2]) / bills[1] * 100
    p.append('<text x="%d" y="%d" class="lb" fill="%s">AI saves %.2f SAR/day vs Rule-Based (−%.1f%%) ≈ %s SAR/year</text>'
             % (ax, ay + ah + 62, GREEN, bills[1] - bills[2], sv, "{:,.0f}".format((bills[1] - bills[2]) * 365)))

    # --- panel B: peak + breaker bands ---
    bx, by, bwid, bh = 560, 90, 380, 290
    mxp = 320.0
    p.append('<text x="%d" y="%d" class="vl">Peak grid demand (kW) and SEC breaker band</text>' % (bx, by - 12))
    bands = [(0, 99, "20–99 A\n350 SAR/mo"), (99, 199, "100–199 A\n500 SAR/mo"),
             (199, 299, "200–299 A\n700 SAR/mo"), (299, 460, "300+ A\n900 SAR/mo")]
    k = 1000.0 / (3 ** 0.5 * 400.0 * 0.893)        # kW -> A
    shades = ["#eaf6ee", "#f2f8ec", "#fdf6e8", "#fdeeea"]
    band_labels = []
    for (a0, a1, lab), sh in zip(bands, shades):
        k0, k1 = a0 / k, min(a1 / k, mxp)
        if k0 >= mxp:
            continue
        y0 = by + bh - bh * k1 / mxp
        y1 = by + bh - bh * k0 / mxp
        p.append('<rect x="%d" y="%.1f" width="%d" height="%.1f" fill="%s"/>' % (bx, y0, bwid, y1 - y0, sh))
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#c9d2e0" stroke-dasharray="4 3"/>' % (bx, y0, bx + bwid, y0))
        band_labels.append((y0, lab))
    for i in range(5):
        y = by + bh - bh * i / 4
        p.append('<text x="%d" y="%.1f" class="lbs" text-anchor="end">%d</text>' % (bx - 8, y + 4, mxp * i / 4))
    p.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="axb"/>' % (bx, by + bh, bx + bwid, by + bh))
    for i, (v, c) in enumerate(zip(peaks, cols)):
        x = bx + bwid * (i + 0.5) / len(peaks) - bw / 2
        h = bh * v / mxp
        p.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="%s"/>' % (x, by + bh - h, bw, h, c))
        p.append('<text x="%.1f" y="%.1f" class="vl" text-anchor="middle">%.1f</text>' % (x + bw / 2, by + bh - h - 20, v))
        p.append('<text x="%.1f" y="%.1f" class="lbs" text-anchor="middle">%.0f A</text>' % (x + bw / 2, by + bh - h - 7, v * k))
        for j, ln in enumerate(names[i].split("\n")):
            p.append('<text x="%.1f" y="%.1f" class="lbs" text-anchor="middle">%s</text>' % (x + bw / 2, by + bh + 18 + j * 13, esc(ln)))
    for y0, lab in band_labels:
        lines = lab.split("\n")
        p.append('<rect x="%d" y="%.1f" width="84" height="%d" fill="#ffffff" opacity="0.82" rx="2"/>'
                 % (bx + bwid - 88, y0 + 3, 11 * len(lines) + 4))
        for j, ln in enumerate(lines):
            p.append('<text x="%d" y="%.1f" class="lbs" text-anchor="end">%s</text>'
                     % (bx + bwid - 6, y0 + 14 + j * 11, esc(ln)))
    p.append('<text x="%d" y="%d" class="lb" fill="%s">AI cuts peak %.1f kW (−%.1f%%) — two breaker bands lower, 900 → 500 SAR/month</text>'
             % (bx, by + bh + 62, GREEN, peaks[1] - peaks[2], (peaks[1] - peaks[2]) / peaks[1] * 100))
    p.append('<text x="24" y="%d" class="lbs">Source: outputs/scenario_comparison.csv · breaker current at 400 V three-phase, PF 0.893</text>' % (H - 12))
    p.append("</svg>")
    open(os.path.join(FIG, "fig1_scenario_comparison.svg"), "w", encoding="utf-8").write("\n".join(p))


# ------------------------------------------------ figure 2: 24-hour profiles
def fig2():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "hourly_dispatch_ai.csv"))))
    load = [float(r["Load_kW"]) for r in rows]
    sol  = [float(r["Solar_PV_kW"]) for r in rows]
    grid = [float(r["Grid_Import_kW"]) for r in rows]
    rule = [float(r["RuleBased_Grid_kW"]) for r in rows]
    soc  = [float(r["SOC_pct"]) for r in rows]

    W, H = 980, 590
    ax, ay, aw, ah = 70, 92, 850, 270
    bx, by, bh = ax, 430, 90
    mx = 300.0

    def X(i): return ax + aw * i / 23.0
    def Y(v): return ay + ah - ah * v / mx

    def path(series):
        return "M" + " L".join("%.1f,%.1f" % (X(i), Y(v)) for i, v in enumerate(series))

    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" class="t">' % (W, H, W, H)]
    p.append("<style>%s</style>" % CSS)
    p.append('<rect width="%d" height="%d" fill="#fff"/>' % (W, H))
    p.append('<text x="24" y="30" class="hd">Figure 2 — 24-Hour Power Flow and Battery State under AI Control</text>')
    p.append('<text x="24" y="50" class="sb">Riyadh industrial facility · 150 kWp PV · 500 kWh BESS · SEC industrial tariff</text>')

    for i in range(7):
        y = ay + ah - ah * i / 6
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="gl"/>' % (ax, y, ax + aw, y))
        p.append('<text x="%d" y="%.1f" class="lbs" text-anchor="end">%d</text>' % (ax - 8, y + 4, mx * i / 6))
    p.append('<text x="%d" y="%d" class="lb" transform="rotate(-90 %d %d)" text-anchor="middle">Power (kW)</text>' % (26, ay + ah / 2, 26, ay + ah / 2))
    p.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="axb"/>' % (ax, ay + ah, ax + aw, ay + ah))
    for i in range(0, 24, 2):
        p.append('<text x="%.1f" y="%d" class="lbs" text-anchor="middle">%02d</text>' % (X(i), ay + ah + 16, i))

    # solar fill
    p.append('<path d="%s L%.1f,%.1f L%.1f,%.1f Z" fill="%s" opacity="0.18"/>'
             % (path(sol), X(23), Y(0), X(0), Y(0), AMBER))
    # the AI cap line
    cap = max(grid)
    p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1.6" stroke-dasharray="6 4"/>'
             % (ax, Y(cap), ax + aw, Y(cap), GREEN))
    p.append('<text x="%d" y="%.1f" class="lb" fill="%s">AI grid cap %.1f kW (196 A)</text>' % (ax + 6, Y(cap) - 7, GREEN, cap))

    for series, col, wid, dash in ((rule, GREY, 2, "5 4"), (load, PURPLE, 2, ""),
                                   (sol, AMBER, 2, ""), (grid, GREEN, 2.6, "")):
        p.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" %s stroke-linejoin="round"/>'
                 % (path(series), col, wid, ('stroke-dasharray="%s"' % dash) if dash else ""))

    # annotations
    # 12:00 lunch dip - label placed below the curve with a leader line
    p.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (X(12), Y(load[12]), PURPLE))
    p.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
             % (X(12), Y(load[12]) + 6, X(12), Y(load[12]) + 26, PURPLE))
    p.append('<rect x="%.1f" y="%.1f" width="178" height="17" rx="3" fill="#fff" opacity="0.9"/>'
             % (X(12) - 89, Y(load[12]) + 26))
    p.append('<text x="%.1f" y="%.1f" class="lbs" text-anchor="middle" fill="%s">12:00 lunch shutdown — 32 kW</text>'
             % (X(12), Y(load[12]) + 38, PURPLE))
    # 19:00 true peak
    p.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (X(19), Y(rule[19]), "#6b7a90"))
    p.append('<text x="%.1f" y="%.1f" class="lbs" text-anchor="end">19:00 true peak — Rule-Based 203.9 kW</text>'
             % (X(19) - 10, Y(rule[19]) - 10))

    lx, ly = ax + 8, ay + 10
    for i, (lab, col, dash) in enumerate((("Facility load", PURPLE, ""), ("Solar PV", AMBER, ""),
                                          ("Grid import — AI", GREEN, ""), ("Grid import — Rule-Based", GREY, "5 4"))):
        p.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.4" %s/>'
                 % (lx + i * 200, ly, lx + 26 + i * 200, ly, col, ('stroke-dasharray="%s"' % dash) if dash else ""))
        p.append('<text x="%d" y="%d" class="lg">%s</text>' % (lx + 32 + i * 200, ly + 4, lab))

    # SOC panel
    p.append('<text x="%d" y="%d" class="vl">Battery state of charge (%%)</text>' % (bx, by - 12))
    for v, lab in ((95, "95 % ceiling"), (5, "5 % floor")):
        y = by + bh - bh * v / 100.0
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#d05b5b" stroke-width="1.2" stroke-dasharray="5 4"/>' % (bx, y, bx + aw, y))
        p.append('<text x="%d" y="%.1f" class="lbs" fill="#b04646">%s</text>' % (bx + aw + 6, y + 4, lab))
    socp = "M" + " L".join("%.1f,%.1f" % (X(i), by + bh - bh * v / 100.0) for i, v in enumerate(soc))
    p.append('<path d="%s L%.1f,%.1f L%.1f,%.1f Z" fill="%s" opacity="0.15"/>' % (socp, X(23), by + bh, X(0), by + bh, SKY))
    p.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (socp, SKY))
    p.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="axb"/>' % (bx, by + bh, bx + aw, by + bh))
    for i in range(0, 24, 2):
        p.append('<text x="%.1f" y="%d" class="lbs" text-anchor="middle">%02d</text>' % (X(i), by + bh + 16, i))
    p.append('<text x="%d" y="%d" class="lb" text-anchor="middle">Hour of day (Riyadh local time)</text>' % (ax + aw / 2, by + bh + 36))
    p.append('<text x="24" y="%d" class="lbs">Source: outputs/hourly_dispatch_ai.csv · SOC reaches exactly the 5 %% floor at 20:00 — full utilisation, no violation</text>' % (H - 10))
    p.append("</svg>")
    open(os.path.join(FIG, "fig2_24h_power_flow.svg"), "w", encoding="utf-8").write("\n".join(p))


if __name__ == "__main__":
    fig1(); fig2()
    print("Figures written to docs/figures/:")
    for f in sorted(os.listdir(FIG)):
        print("  %s  (%d bytes)" % (f, os.path.getsize(os.path.join(FIG, f))))
