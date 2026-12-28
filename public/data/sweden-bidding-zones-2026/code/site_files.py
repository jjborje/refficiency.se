"""Writes the insight's own files into the site clone: page, thumbnail and downloads. Prints the tables in the text.
Files written, with ID = sweden-bidding-zones-2026:
  public/pieces/ID/index.html      src/content/insights/ID/thumbnail.svg
  public/data/ID/                  zones.csv, borders.csv, daily.csv, map-*.png, daily-2026.png"""
import csv, json, os, re, shutil, sys
import pandas as pd
from load import *
from rounding2 import controlled_round

ID = "sweden-bidding-zones-2026"
DD, PD, CD = (os.path.join(SITE, d, ID) for d in ("public/data", "public/pieces", "src/content/insights"))
for d in (DD, PD, CD):
    if not os.path.isdir(d): sys.exit(f"{d} does not exist. Is BZ_SITE a clone of refficiency.se?")
OUT = os.path.join(WORK, "out")
M = json.load(open(os.path.join(WORK, "monthly.json"))); D = pd.read_pickle(os.path.join(WORK, "daily.pkl"))
read = lambda p: open(p, encoding="utf-8").read()
def write(p, s):
    with open(p, "w", encoding="utf-8") as f: f.write(s)
ALL, TAB = [key(m) for m in MONTHS], [key(m) for m in TABS]
name_of = {key(m): EN[m] for m in MONTHS}
if FULL: TAB, name_of[PERIOD] = TAB + [PERIOD], PERIOD_NAME
trueD = {m: controlled_round(M[m], 1000)["trueD"] for m in ALL}
g = lambda v: f"{v * 1000:.1f}"

# ---------- downloads (unrounded)
def rows_to(name, header, rows):
    with open(os.path.join(DD, name), "w", newline="", encoding="utf-8") as f: csv.writer(f, lineterminator="\n").writerows([header] + rows)
rows = []
for m in ALL:
    for z in ZONES:
        d = M[m]["Z"][z]; rows.append([m, z, g(d["gen"]), g(d["load"]), g(trueD[m][z]), f"{d['price']:.2f}", f"{d['price_w']:.2f}", f"{d['price_sek']:.1f}", f"{d['price_w_sek']:.1f}"])
    for n in NB:
        d = M[m]["WP"][n]; rows.append([m, n, "", "", "", f"{d['simple']:.2f}", f"{d['weighted']:.2f}", "", ""])
rows_to("zones.csv", ["month", "zone", "production_GWh", "consumption_GWh", "data_imbalance_GWh", "price_simple_EUR_MWh", "price_weighted_EUR_MWh", "price_simple_SEK_MWh", "price_weighted_SEK_MWh"], rows)
early = MONTHS[0] < JAO_FROM; rows = []
for m in ALL:
    A = M[m]; source = "JAO" if int(m[5:]) >= JAO_FROM else f"ENTSO-E {EARLY}"
    for k in list(INNER) + list(A["X"]):
        a, b = ends(k); fl = A["I"].get(k) or A["X"][k]; o, i = (fl["down"], fl["up"]) if k in INNER else (fl["out"], fl["inn"]); c = A["CI"][k]
        rows.append([m, k, a, b, g(o), g(i), g(o - i), g(c["sdac_TWh"]), f"{c['total_MSEK']:.2f}", c["share"], f"{c['svk_MSEK']:.2f}"] + ([source] if early else []))
rows_to("borders.csv", ["month", "border", "from", "to", "physical_from_to_GWh", "physical_to_from_GWh", "physical_net_GWh", "day_ahead_net_GWh",
        "congestion_income_MSEK", "svk_share", "svk_congestion_income_MSEK"] + (["day_ahead_source"] if early else []), rows)
rows_to("daily.csv", ["date"] + [f"{z}_EUR_MWh" for z in ZONES] + [f"{z}_SEK_MWh" for z in ZONES] + ["svk_income_within_sweden_MSEK", "svk_income_interconnectors_MSEK"],
        [[d.date().isoformat()] + [f"{r[z]:.2f}" for z in ZONES] + [f"{r[z + '_sek']:.1f}" for z in ZONES] + [f"{r.svk_inner:.2f}", f"{r.svk_inter:.2f}"] for d, r in D.iterrows()])
for k in TAB: shutil.copy(os.path.join(OUT, f"map-{k}.png"), DD)
shutil.copy(os.path.join(OUT, f"daily-{YEAR}.png"), DD)

# ---------- thumbnail: average price in SE1-SE4 over the period
H = [72 * M[PERIOD]["Z"][z]["price"] / max(M[PERIOD]["Z"][x]["price"] for x in ZONES) for z in ZONES]
f2 = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
write(os.path.join(CD, "thumbnail.svg"), '<svg xmlns="http://www.w3.org/2000/svg" class="mini" viewBox="0 0 168 96" preserveAspectRatio="xMidYMid meet" aria-hidden="true">\n'
      + "".join(f'<rect x="{14 + 38 * i}" y="{f2(86 - h)}" width="26" height="{f2(h)}" fill="var(--{"c2" if h == max(H) else "ink"})" />\n' for i, h in enumerate(H)) + "</svg>\n")

# ---------- interactive page: daily chart and tabs with the maps. Font and frame script come from the live page
LIVE = read(os.path.join(PD, "index.html"))
ff = "\n".join(l for l in LIVE.splitlines() if l.startswith("@font-face{font-family:'Inter';"))
assert ff.count("@font-face") == 2
RESIZE = re.findall(r"<script>if\(parent!==self\).*?</script>", LIVE)[-1]
DIR = ID
label = lambda m: f"{name_of[m]} map" if m != PERIOD else "full-year map"
tabs = "".join(f'<button role="tab" id="tab-{m}" aria-controls="p-{m}" aria-selected="false" tabindex="-1">{name_of[m]}</button>' for m in TAB)
panels = "".join(
    f'<section role="tabpanel" id="p-{m}" aria-labelledby="tab-{m}" hidden><div class="fig">{read(os.path.join(OUT, f"map-{m}.svg"))}</div>'
    f'<p class="dl"><a href="/data/{DIR}/map-{m}.png" download>Download the {label(m)} (PNG)</a></p></section>' for m in TAB)
chart = read(os.path.join(OUT, f"daily-{YEAR}.svg"))
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sweden’s bidding zones SE1–SE4, month by month, 2026</title>
<style>
{ff}
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#11110f);--ink:light-dark(#000000,#f5f4ee);--soft:light-dark(#55554f,#b3b1a6);--line:light-dark(#e3e2da,#37362f);--mark:light-dark(#f7d417,#8a7400);--focus:light-dark(#1557c0,#7fb0ff)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html,body{{background:var(--bg)}}
body{{margin:0;color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif}}
.wrap{{max-width:1160px;margin:0 auto;padding:0 24px 8px}}
@media (max-width:600px){{.wrap{{padding:0 16px 8px}}}}
h2{{font:700 26px/1.15 Inter,system-ui,sans-serif;letter-spacing:-.01em;margin:48px 0 16px}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}}
.tabs button{{font:600 16px/1 Inter,system-ui,sans-serif;min-height:44px;padding:0 16px;border:2px solid var(--ink);background:var(--bg);color:var(--ink);cursor:pointer}}
.tabs button:hover{{background:var(--mark)}}
.tabs button[aria-selected=true]{{background:var(--ink);color:var(--bg)}}
:focus-visible{{outline:3px solid var(--focus);outline-offset:3px}}
.fig{{max-width:740px}}
@media (min-width:760px){{.fig{{margin-left:-24px}}}}
.fig svg{{display:block;width:100%;height:auto}}
.th{{font:500 14px Inter,system-ui,sans-serif;fill:var(--ink)}}
.ts{{font:400 12px Inter,system-ui,sans-serif;fill:var(--soft)}}
.tt{{font:600 17px Inter,system-ui,sans-serif;fill:var(--ink)}}
.grid{{stroke:var(--line);stroke-width:1}}
.axis{{stroke:var(--soft);stroke-width:1}}
.l1{{stroke:light-dark(#f0b49c,#7a4634)}}.l2{{stroke:light-dark(#e07a52,#b8603a)}}.l3{{stroke:light-dark(#a8441f,#ec9068)}}.l4{{stroke:light-dark(#4a1b0c,#ffd2c0)}}
.bin{{fill:light-dark(#257de0,#4d94ea)}}.bout{{fill:light-dark(#b4b2a9,#6b6960)}}
.hit{{fill:transparent}}.hit:hover{{fill:light-dark(rgba(0,0,0,.07),rgba(255,255,255,.1))}}
.dl{{margin:14px 0 0;font-size:15px;color:var(--soft)}}
a{{color:inherit;text-decoration:underline;text-decoration-color:var(--mark);text-decoration-thickness:3px;text-underline-offset:3px}}
a:hover{{background:var(--mark)}}
</style>
</head>
<body>
<div class="wrap">
<div class="fig">{chart}</div>
<p class="dl"><a href="/data/{DIR}/daily-2026.png" download>Download the chart (PNG)</a> · <a href="/data/{DIR}/daily.csv" download>daily data (CSV)</a></p>
<h2>Maps, month by month</h2>
<div class="tabs" role="tablist" aria-label="Month">{tabs}</div>
{panels}
</div>
<script>
const tabs=[...document.querySelectorAll('[role=tab]')];
const show=(t,focus)=>{{for(const b of tabs){{const on=b===t;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=!on}}if(focus)t.focus()}};
tabs.forEach((b,i)=>{{b.addEventListener('click',()=>show(b));b.addEventListener('keydown',e=>{{const n=tabs.length;const j={{ArrowRight:(i+1)%n,ArrowLeft:(i-1+n)%n,Home:0,End:n-1}}[e.key];if(j!==undefined){{e.preventDefault();show(tabs[j],true)}}}})}});
show(tabs[tabs.length-1]);
</script>
{RESIZE}
</body>
</html>
'''
write(os.path.join(PD, "index.html"), page)

# ---------- the tables and figures in the text
whole = lambda v: f"{round(v):,}"
svk = {k: sum(v["svk_MSEK"] for v in M[k]["CI"].values()) for k in ALL + [PERIOD]}
inner = {k: sum(M[k]["CI"][b]["svk_MSEK"] for b in INNER) for k in ALL + [PERIOD]}
price_rows, inc_rows = [], []
for k in ALL + [PERIOD]:
    lab = f"**{PERIOD_NAME}**" if k == PERIOD else name_of[k]
    price_rows.append(f"| {lab} | " + " | ".join(f"€{M[k]['Z'][z]['price']:.0f} · SEK {M[k]['Z'][z]['price_sek']:,.0f}" for z in ZONES) + " |")
    inc_rows.append(f"| {lab} | {whole(svk[k])} | {whole(inner[k])} | {whole(svk[k] - inner[k])} |")
short = {k: -1000 * sum(trueD[k].values()) for k in ALL}      # GWh of production missing per month
short_all = sum(short.values()) / 1000; gen_all = sum(M[PERIOD]["Z"][z]["gen"] for z in ZONES)
print("\nPrices, simple average:", *price_rows, sep="\n")
print("\nSvenska kraftnät's congestion income, SEK million: total, within Sweden, interconnectors", *inc_rows, sep="\n")
print(f"\nMissing production: {min(short.values()):.0f}-{max(short.values()):.0f} GWh per month, {short_all:.1f} TWh or {100 * short_all / gen_all:.1f}% of production")
print("Data gaps, hours:", *(f"  {m} {what}: {h:g}" for what, m, h in M["_gaps"]), sep="\n")
