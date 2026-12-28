"""Maps and daily chart -> WORK/out/*.svg and *.png. Needs cairosvg, Pillow and the Inter font."""
import io, json, os, re, sys
import cairosvg, numpy as np, pandas as pd
from PIL import Image
from load import *
from rounding2 import controlled_round
from mapgen_en import make_map
from chartgen import make_chart, LIGHT_CSS

OUT = os.path.join(WORK, "out"); os.makedirs(OUT, exist_ok=True)
M = json.load(open(os.path.join(WORK, "monthly.json"))); SEK = rates()
STY = {"th": 'font-size="14" font-weight="500" fill="#1a1a1a"', "ts": 'font-size="12" fill="#666666"', "tt": 'font-size="17" font-weight="600" fill="#1a1a1a"'}
def to_png(svg, path):
    def rep(m):
        cls, rest = m.group(1), m.group(2); attrs = STY[cls]
        sm = re.search(r'style="fill:([^"]+)"', rest)
        if sm: attrs = re.sub(r'fill="[^"]+"', f'fill="{sm.group(1)}"', attrs); rest = rest.replace(sm.group(0), "")
        return f'<text font-family="Inter" {attrs}{rest}>'
    s = re.sub(r'<text class="(th|ts|tt)"([^>]*)>', rep, svg)
    Wd, H = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', s).groups())
    s = s.replace("<svg ", f'<svg xmlns="http://www.w3.org/2000/svg" width="{2 * Wd}" height="{2 * H}" ', 1)
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), background_color="white"))).convert("RGB")
    a = np.asarray(im); nz = np.where((a < 250).any(axis=2)); pad = 32
    im = im.crop((max(0, nz[1].min() - pad), max(0, nz[0].min() - pad), min(im.width, nz[1].max() + pad), min(im.height, nz[0].max() + pad)))
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path)
problems = []
def draw(k, title, period, S, K, early):
    svg, bad = make_map(M[k], controlled_round(M[k], S), K, title, period, sid=k, early=early)
    with open(os.path.join(OUT, f"map-{k}.svg"), "w", encoding="utf-8") as f: f.write(svg)
    to_png(svg, os.path.join(OUT, f"map-{k}.png"))
    print("map", k, "layout problems:", bad or "none"); problems.extend(bad)
for m in TABS:
    last = pd.Period(key(m)).days_in_month
    draw(key(m), f"{EN[m]} {YEAR}", f"1–{last} {EN[m]} {YEAR}", 1000, 7.0, None)
if FULL: draw(PERIOD, f"Full year {YEAR}", f"1 January–31 December {YEAR}", 10, 0.6, EARLY)

D = pd.read_pickle(os.path.join(WORK, "daily.pkl"))
title = "Daily prices and congestion income, " + (str(YEAR) if FULL else f"{PERIOD_NAME} {YEAR}")
svg = make_chart(D, title, sum(SEK[m] for m in MONTHS) / len(MONTHS), early=EARLY if MONTHS[0] < JAO_FROM else None)
with open(os.path.join(OUT, f"daily-{YEAR}.svg"), "w", encoding="utf-8") as f: f.write(svg)
H = int(re.search(r'viewBox="0 0 720 (\d+)"', svg).group(1))
s = svg.replace("<svg ", f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{2 * H}" ', 1).replace("</title>", "</title><style>" + LIGHT_CSS + "</style>", 1)
cairosvg.svg2png(bytestring=s.encode(), write_to=os.path.join(OUT, f"daily-{YEAR}.png"), background_color="white")
print("chart ok")
if problems: sys.exit("Fix the layout problems above before publishing")
