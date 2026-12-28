"""SE1-SE4 map as SVG, English labels, Swedish zone prices in EUR and SEK. Classes th/ts/tt are styled by the page."""
import html
from PIL import ImageFont
FD = "/usr/share/fonts/opentype/inter/"
FONTS = {"th": ImageFont.truetype(FD + "Inter-Medium.otf", 14), "ts": ImageFont.truetype(FD + "Inter-Regular.otf", 12), "tt": ImageFont.truetype(FD + "Inter-SemiBold.otf", 17)}
W = lambda s, c: FONTS[c].getlength(s) * 1.10
BINS = [(50, "#FAECE7", "#4A1B0C"), (90, "#F5C4B3", "#4A1B0C"), (120, "#F0997B", "#4A1B0C"), (1e9, "#993C1D", "#FFFFFF")]
col = lambda p: next((fill, txt) for lim, fill, txt in BINS if p < lim)
BLUE, GREY = "#257de0", "#878787"
VW = 720; LX0, LX1 = 24, 124; ZX0, ZX1 = 244, 476; RX0, RX1 = 596, 696; ZH = 166
ZY = {"SE1": 40, "SE2": 290, "SE3": 540, "SE4": 790}
NBS = [("SE1-NO4", "L", "SE1", 0), ("SE2-NO4", "L", "SE2", -36), ("SE2-NO3", "L", "SE2", 36), ("SE3-NO1", "L", "SE3", -36), ("SE3-DK1", "L", "SE3", 36),
       ("SE4-DK2", "L", "SE4", -36), ("SE4-DE-LU", "L", "SE4", 36), ("SE1-FI", "R", "SE1", 0), ("SE3-FI", "R", "SE3", 0), ("SE4-LT", "R", "SE4", -36), ("SE4-PL", "R", "SE4", 36)]
NAME = {"NO4": "NO4", "NO3": "NO3", "NO1": "NO1", "DK1": "DK1", "DK2": "DK2", "DE-LU": "DE", "FI": "FI", "LT": "LT", "PL": "PL"}
PILL = {"pos": ("#EEEDFE", "#534AB7", "#3C3489"), "neg": ("#FCEBEB", "#A32D2D", "#791F1F"), "na": ("#EFEFEF", "#878787", "#444444")}
f_ = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
def kr(v):
    r = round(v); return ("SEK −" if r < 0 else "SEK ") + f"{abs(r):,}m"
EARLY_TEXT = {"physical": "ENTSO-E’s physical flows"}
def make_map(A, R, K, title, period, sid="map", early=None):
    src = f"JAO, SDAC; January–May: {EARLY_TEXT[early]}" if early else "JAO, SDAC"
    S = R["S"]; unit = "GWh" if S == 1000 else "TWh"
    num = lambda v: f"{abs(v):,}" if S == 1000 else f"{abs(v) / 10:.1f}"
    sgn = lambda v: ("+" if v > 0 else "−" if v < 0 else "±") + num(v)
    small = "<1" if S == 1000 else "<0.1"
    Sx, T, B = [], [], []
    def text(x, y, s, cls, an="start", fill=None):
        st = f' style="fill:{fill}"' if fill else ""
        T.append(f'<text class="{cls}" x="{f_(x)}" y="{f_(y)}" text-anchor="{an}" dominant-baseline="central"{st}>{html.escape(s, quote=False)}</text>')
        w = W(s, cls); x0 = x - w if an == "end" else (x - w / 2 if an == "middle" else x); h = 14 if cls != "ts" else 12
        B.append((x0, y - h / 2, x0 + w, y + h / 2, s))
    def rect(x, y, w, h, fill, rx=6, stroke="#D85A30"):
        sk = f' stroke="{stroke}" stroke-width="0.5"' if stroke else ""
        Sx.append(f'<rect x="{f_(x)}" y="{f_(y)}" width="{f_(w)}" height="{f_(h)}" rx="{rx}" fill="{fill}"{sk}/>')
    def pill(xc, yc, s, kind="pos", an="middle"):
        fill, stroke, tc = PILL[kind]; w = W(s, "ts") + 16; h = 18; x0 = xc - w / 2 if an == "middle" else xc
        Sx.append(f'<rect x="{f_(x0)}" y="{f_(yc - h / 2)}" width="{f_(w)}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="0.5"/>')
        text(x0 + w / 2, yc, s, "ts", "middle", fill=tc); B[-1] = (x0, yc - h / 2, x0 + w, yc + h / 2, s)
    def harrow(xa, xb, y, w, color, dashed=False):
        if dashed:
            Sx.append(f'<line x1="{f_(xa)}" y1="{f_(y)}" x2="{f_(xb)}" y2="{f_(y)}" stroke="{color}" stroke-width="1.2" stroke-dasharray="4 3"/>'); return
        sg = 1 if xb > xa else -1; hl = 9; hw = max(w / 2 + 4, 5); xh = xb - sg * hl
        Sx.append(f'<path d="M{f_(xa)} {f_(y - w / 2)}L{f_(xh)} {f_(y - w / 2)}L{f_(xh)} {f_(y - hw)}L{f_(xb)} {f_(y)}L{f_(xh)} {f_(y + hw)}L{f_(xh)} {f_(y + w / 2)}L{f_(xa)} {f_(y + w / 2)}Z" fill="{color}"/>')
    def varrow(x, ya, yb, w, color):
        hl = 12; hw = w / 2 + 6; yh = yb - hl
        Sx.append(f'<path d="M{f_(x - w / 2)} {f_(ya)}L{f_(x - w / 2)} {f_(yh)}L{f_(x - hw)} {f_(yh)}L{f_(x)} {f_(yb)}L{f_(x + hw)} {f_(yh)}L{f_(x + w / 2)} {f_(yh)}L{f_(x + w / 2)} {f_(ya)}Z" fill="{color}"/>')
    Z, X, I, P, WP, CI = A["Z"], A["X"], A["I"], A["P"], A["WP"], A["CI"]
    for z, y in ZY.items():
        d = Z[z]; q = R["zone"][z]; fill, tc = col(d["price"])
        rect(ZX0, y, ZX1 - ZX0, ZH, fill, 8)
        text(ZX0 + 14, y + 22, z, "th", fill=tc)
        text(ZX1 - 14, y + 22, f"€{d['price']:.0f}/MWh", "th", "end", fill=tc)
        text(ZX1 - 14, y + 42, f"SEK {d['price_sek']:,.0f}/MWh", "th", "end", fill=tc)
        text(ZX1 - 14, y + 62, f"weighted €{d['price_w']:.0f} · SEK {d['price_w_sek']:,.0f}", "ts", "end", fill=tc)
        text(ZX0 + 14, y + 88, f"Production {num(q['gen'])} {unit}", "ts", fill=tc)
        text(ZX0 + 14, y + 108, f"Consumption {num(q['load'])} {unit}", "ts", fill=tc)
        text(ZX0 + 14, y + 128, ("Surplus " if q["bal"] >= 0 else "Deficit ") + sgn(q["bal"]) + f" {unit}", "ts", fill=tc)
        text(ZX0 + 14, y + 148, f"Data imbalance {sgn(q['diff'])} {unit}", "ts", fill=tc)
    xc = (ZX0 + ZX1) / 2
    for a, b in (("SE1", "SE2"), ("SE2", "SE3"), ("SE3", "SE4")):
        d = I[f"{a}-{b}"]; q = R["arrow"][f"{a}-{b}"]; w = max(d["net"] * K, 2); ya, yb = ZY[a] + ZH + 3, ZY[b] - 3
        varrow(xc, ya, yb, w, BLUE); ym = (ya + yb) / 2; xl = xc + max(w / 2, 6) + 14
        text(xl, ym - 22, f"{num(q['net'])} {unit}", "th")
        tiny = d["up"] * S < 0.5
        text(xl, ym - 4, f"north {small}" if tiny else f"south {num(q['out'])} · north {num(q['inn'])}", "ts")
        v = CI[f"{a}-{b}"]["svk_MSEK"]; pill(xl, ym + 18, kr(v), "pos" if v >= 0 else "neg", an="start")
    for key, side, z, dy in NBS:
        nb = key.split("-", 1)[1]; p = P["DE" if nb == "DE-LU" else nb]; fill, tc = col(p)
        yc = ZY[z] + ZH / 2 + dy; nx0, nx1 = (LX0, LX1) if side == "L" else (RX0, RX1)
        rect(nx0, yc - 29, nx1 - nx0, 58, fill, 6)
        text((nx0 + nx1) / 2, yc - 14, NAME[nb], "th", "middle", fill=tc); text((nx0 + nx1) / 2, yc + 3, f"€{p:.0f}/MWh", "ts", "middle", fill=tc)
        text((nx0 + nx1) / 2, yc + 18, f"weighted €{WP[nb]['weighted']:.0f}", "ts", "middle", fill=tc)
        d = X[key]; q = R["arrow"][key]; net = q["net"]; w = max(abs(d["net"]) * K, 1.6)
        zedge, nedge = (ZX0 - 2, LX1 + 2) if side == "L" else (ZX1 + 2, RX0 - 2)
        if net == 0: harrow(zedge, nedge, yc, w, GREY, dashed=True); top = "≈0"
        elif net > 0: harrow(zedge, nedge, yc, w, GREY); top = num(net)
        else: harrow(nedge, zedge, yc, w, GREY); top = num(net)
        xm = (zedge + nedge) / 2; yt = yc - max(w / 2, 5) - 4
        text(xm, yt - 21, top, "th", "middle"); text(xm, yt - 7, f"out {num(q['out'])} · in {num(q['inn'])}", "ts", "middle")
        yp = yc + max(w / 2, 5) + 12
        if nb == "DE-LU": pill(xm, yp, "Baltic Cable AB", "na")
        else:
            v = CI[key]["svk_MSEK"]; pill(xm, yp, kr(v), "pos" if v >= 0 else "neg")
    svk = sum(v["svk_MSEK"] for v in CI.values()); inner = sum(CI[k]["svk_MSEK"] for k in ("SE1-SE2", "SE2-SE3", "SE3-SE4"))
    ly = ZY["SE4"] + ZH + 44; lx = LX0
    text(lx, ly, "Average price:", "ts"); lx += W("Average price:", "ts") + 10
    for lab, (lim, fill, tc) in zip(["< €50", "€50–90", "€90–120", "≥ €120/MWh"], BINS):
        rect(lx, ly - 7, 14, 14, fill, 3, stroke="#993C1D"); text(lx + 20, ly, lab, "ts"); lx += 20 + W(lab, "ts") + 16
    ly2 = ly + 26
    Sx.append(f'<rect x="{LX0}" y="{ly2 - 3}" width="22" height="6" fill="{BLUE}"/>'); text(LX0 + 30, ly2, "Within Sweden", "ts")
    lx = LX0 + 30 + W("Within Sweden", "ts") + 18
    Sx.append(f'<rect x="{f_(lx)}" y="{ly2 - 2}" width="22" height="4" fill="{GREY}"/>'); text(lx + 30, ly2, "To neighbours (out = from Sweden)", "ts")
    text(lx + 30 + W("To neighbours (out = from Sweden)", "ts") + 18, ly2, "Arrow width = net flow", "ts")
    ly3 = ly2 + 28
    pill(LX0, ly3, "SEK m", "pos", an="start")
    text(LX0 + W("SEK m", "ts") + 24, ly3, f"Svenska kraftnät’s congestion income: {kr(svk)}, of which {kr(inner)} within Sweden", "ts")
    fy = ly3 + 28
    def wrap(par, maxw=VW - 2 * LX0):
        out, cur = [], ""
        for wd in par.split(" "):
            nxt = (cur + " " + wd).strip()
            if W(nxt, "ts") > maxw and cur: out.append(cur); cur = wd
            else: cur = nxt
        return out + [cur]
    gen = sum(Z[z]["gen"] for z in Z); Dt = R["Dtot"]
    gap = (f"{num(round(-Dt * S))}\u00a0{unit} is missing, {100 * -sum(R['trueD'].values()) / gen:.1f}%" if Dt < 0 else f"{num(round(Dt * S))}\u00a0{unit} too much")
    rnd = "Figures are rounded so that every zone balances." + ("" if S == 1000 else " Single figures can therefore differ by 0.1\u00a0TWh from ordinary rounding.")
    FOOT = (wrap(f"{period}, {unit}. Flows and production: ENTSO-E (physical flows). Day-ahead prices: first figure = simple time average, weighted = weighted by the zone’s consumption each quarter-hour (ENTSO-E). SEK prices are converted with the Riksbank’s monthly average EUR/SEK rate.")
            + wrap(f"Data imbalance = production − consumption − net outflow, including to other Swedish zones. In ENTSO-E’s data, production does not cover consumption and flows: {gap}. {rnd}")
            + wrap(f"Congestion income = price difference × day-ahead flow ({src}). Svenska kraftnät’s share: 100% within Sweden, 50% on interconnectors; SE4–DE goes to Baltic Cable AB. Converted with the Riksbank’s monthly average EUR/SEK rate. FI and NO4 appear twice because they border two Swedish zones."))
    for i, s_ in enumerate(FOOT): text(LX0, fy + 17 * i, s_, "ts")
    H = round(fy + 17 * (len(FOOT) - 1) + 22)
    bad = []
    for x0, y0, x1, y1, s in B:
        if x0 < 2 or x1 > VW - 2: bad.append(("OUT", s))
    for i in range(len(B)):
        for j in range(i + 1, len(B)):
            a, b = B[i], B[j]
            if a[4] == b[4] and abs(a[0] - b[0]) < 1: continue
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                inside = (a[0] <= b[0] and a[2] >= b[2] and a[1] <= b[1] and a[3] >= b[3]) or (b[0] <= a[0] and b[2] >= a[2] and b[1] <= a[1] and b[3] >= a[3])
                if not inside: bad.append(("OVERLAP", a[4], b[4]))
    for z, y in ZY.items():  # zone text must stay inside its box
        for x0, y0, x1, y1, s in B:
            if y <= y0 and y1 <= y + ZH and x0 < ZX1 and x1 > ZX0 and (x0 < ZX0 + 8 or x1 > ZX1 - 8): bad.append(("BOX", z, s))
    TOP = 40
    desc = (f"Schematic map of Sweden’s bidding zones SE1 to SE4, {title}. Average price, simple and consumption-weighted: "
            + ", ".join(f"{z} €{Z[z]['price']:.0f} and €{Z[z]['price_w']:.0f} (SEK {Z[z]['price_sek']:,.0f} and {Z[z]['price_w_sek']:,.0f}) per MWh" for z in Z) + ". "
            + f"Svenska kraftnät’s congestion income {kr(svk)}, of which {kr(inner)} within Sweden.")
    svg = (f'<svg viewBox="0 0 {VW} {H + TOP}" role="img" aria-labelledby="t-{sid}"><title id="t-{sid}">Sweden’s bidding zones, {title}: flows, prices and congestion income</title>'
           f'<desc>{html.escape(desc, quote=False)}</desc>'
           f'<text class="tt" x="{LX0}" y="20" dominant-baseline="central">{html.escape(title)}</text>'
           f'<g transform="translate(0 {TOP})">' + "".join(Sx) + "".join(T) + "</g></svg>")
    return svg, bad
