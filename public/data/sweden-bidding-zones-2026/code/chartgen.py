"""Daily time-series chart (SVG): prices per Swedish zone (EUR, SEK axis) and Svk congestion income per day."""
import html, math, pandas as pd
from mapgen_en import EARLY_TEXT
from PIL import ImageFont
FD = "/usr/share/fonts/opentype/inter/"
FONTS = {"th": ImageFont.truetype(FD + "Inter-Medium.otf", 14), "ts": ImageFont.truetype(FD + "Inter-Regular.otf", 12), "tt": ImageFont.truetype(FD + "Inter-SemiBold.otf", 17)}
W = lambda s, c: FONTS[c].getlength(s) * 1.10
f_ = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
MON_EN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}
def make_chart(D, title, rate_avg, sid="daily", early=None):
    src = f"JAO, SDAC; January–May: {EARLY_TEXT[early]}" if early else "JAO, SDAC"
    VW = 720; X0, X1 = 64, 650
    n = len(D); bw = (X1 - X0) / n; xd = lambda i: X0 + (i + 0.5) * bw
    T, S = [], []
    def text(x, y, s, cls, an="start", extra=""):
        T.append(f'<text class="{cls}" x="{f_(x)}" y="{f_(y)}" text-anchor="{an}" dominant-baseline="central"{extra}>{html.escape(s, quote=False)}</text>')
    # ---- panel A: prices
    A0, A1 = 96, 336; pmax = max(100, math.ceil(D[["SE1", "SE2", "SE3", "SE4"]].max().max() / 100) * 100)
    ya = lambda v: A1 - v / pmax * (A1 - A0)
    text(24, 20, title, "tt")
    text(24, 48, "Day-ahead price, daily average", "th")
    lx = X0
    for i, z in enumerate(("SE1", "SE2", "SE3", "SE4")):
        S.append(f'<line class="l{i + 1}" x1="{f_(lx)}" y1="72" x2="{f_(lx + 18)}" y2="72" stroke-width="2.5"/>'); text(lx + 24, 72, z, "ts"); lx += 24 + W(z, "ts") + 18
    for v in range(0, pmax + 1, 100):
        S.append(f'<line class="grid" x1="{X0}" y1="{f_(ya(v))}" x2="{X1}" y2="{f_(ya(v))}"/>'); text(X0 - 8, ya(v), f"€{v}", "ts", "end")
    sek_step = 1000; smax = pmax * rate_avg
    for v in range(0, int(smax) + 1, sek_step):
        text(X1 + 8, ya(v / rate_avg), f"{v:,}", "ts")
    text(X0 - 8, A0 - 16, "€/MWh", "ts", "end"); text(X1 + 8, A0 - 16, "SEK/MWh", "ts")
    for i, z in enumerate(("SE1", "SE2", "SE3", "SE4")):
        pts = " ".join(f"{f_(xd(j))},{f_(ya(v))}" for j, v in enumerate(D[z]))
        S.append(f'<polyline class="l{i + 1}" points="{pts}" fill="none" stroke-width="1.6" stroke-linejoin="round"/>')
    # ---- panel B: congestion income
    B0, B1 = 420, 580; tot = D.svk_inner + D.svk_inter.clip(lower=0); bmax = max(100, math.ceil(tot.max() / 100) * 100)
    yb = lambda v: B1 - v / bmax * (B1 - B0)
    text(24, 376, "Svenska kraftnät’s congestion income per day, SEK million", "th")
    S.append(f'<rect class="bin" x="{X0}" y="394" width="14" height="10"/>'); text(X0 + 20, 399, "Within Sweden", "ts")
    lx = X0 + 20 + W("Within Sweden", "ts") + 18
    S.append(f'<rect class="bout" x="{f_(lx)}" y="394" width="14" height="10"/>'); text(lx + 20, 399, "Interconnectors (Svk’s share)", "ts")
    for v in range(0, bmax + 1, 100):
        S.append(f'<line class="grid" x1="{X0}" y1="{f_(yb(v))}" x2="{X1}" y2="{f_(yb(v))}"/>'); text(X0 - 8, yb(v), f"{v}", "ts", "end")
    w = max(bw - 1, 1)
    for j, (a, b) in enumerate(zip(D.svk_inner, D.svk_inter)):
        x = xd(j) - w / 2
        if a > 0: S.append(f'<rect class="bin" x="{f_(x)}" y="{f_(yb(a))}" width="{f_(w)}" height="{f_(yb(0) - yb(a))}"/>')
        if b > 0: S.append(f'<rect class="bout" x="{f_(x)}" y="{f_(yb(max(a, 0) + b))}" width="{f_(w)}" height="{f_(yb(0) - yb(b))}"/>')
        elif b < 0: S.append(f'<rect class="bout" x="{f_(x)}" y="{f_(yb(0))}" width="{f_(w)}" height="{f_(yb(b) - yb(0))}"/>')
    S.append(f'<line class="axis" x1="{X0}" y1="{f_(yb(0))}" x2="{X1}" y2="{f_(yb(0))}"/>')
    # ---- months: separators and labels
    ms = [(j, d) for j, d in enumerate(D.index) if d.day == 1]
    for k, (j, d) in enumerate(ms):
        x = X0 + j * bw
        if j > 0: S.append(f'<line class="grid" x1="{f_(x)}" y1="{A0}" x2="{f_(x)}" y2="{B1}"/>')
        j2 = ms[k + 1][0] if k + 1 < len(ms) else n
        text(X0 + (j + j2) / 2 * bw, B1 + 18, MON_EN[d.month], "ts", "middle")
    # ---- hover targets, one per day
    for j, (d, r) in enumerate(D.iterrows()):
        tip = (f"{d.day} {MON_EN[d.month]} {d.year}: " + ", ".join(f"{z} €{r[z]:.0f} (SEK {r[z + '_sek']:,.0f})" for z in ("SE1", "SE2", "SE3", "SE4"))
               + f". Congestion income SEK {r.svk_inner + r.svk_inter:,.0f}m, of which SEK {r.svk_inner:,.0f}m within Sweden.")
        S.append(f'<rect class="hit" x="{f_(X0 + j * bw)}" y="{A0}" width="{f_(bw)}" height="{B1 - A0}"><title>{html.escape(tip, quote=False)}</title></rect>')
    def wrap(par, maxw=VW - 48):
        out, cur = [], ""
        for wd in par.split(" "):
            nxt = (cur + " " + wd).strip()
            if W(nxt, "ts") > maxw and cur: out.append(cur); cur = wd
            else: cur = nxt
        return out + [cur]
    foot = wrap(f"Simple average of each day’s quarter-hour day-ahead prices (ENTSO-E). The SEK axis uses the period’s average rate, {rate_avg:.2f}\u00a0SEK/EUR; hover values use each month’s Riksbank average. Congestion income as on the maps: price difference × day-ahead flow ({src}), Svenska kraftnät’s share.")
    for i, s in enumerate(foot): text(24, B1 + 48 + 17 * i, s, "ts")
    for s in foot: assert 24 + W(s, "ts") < VW - 4, s
    assert 24 + W(title, "tt") < VW - 4, title
    H = B1 + 48 + 17 * (len(foot) - 1) + 20
    svg = (f'<svg viewBox="0 0 {VW} {H}" role="img" aria-labelledby="t-{sid}"><title id="t-{sid}">{html.escape(title)}</title>'
           f'<desc>Line chart of the daily average day-ahead price in SE1 to SE4, and bar chart of Svenska kraftnät’s daily congestion income, within Sweden and on interconnectors.</desc>'
           + "".join(S) + "".join(T) + "</svg>")
    return svg
LIGHT_CSS = (".tt{font:600 17px Inter;fill:#1a1a1a}.th{font:500 14px Inter;fill:#1a1a1a}.ts{font:400 12px Inter;fill:#666666}"
             ".grid{stroke:#e3e2da;stroke-width:1}.axis{stroke:#878787;stroke-width:1}.hit{fill:transparent}"
             ".l1{stroke:#f0b49c}.l2{stroke:#e07a52}.l3{stroke:#a8441f}.l4{stroke:#4a1b0c}.bin{fill:#257de0}.bout{fill:#b4b2a9}")
