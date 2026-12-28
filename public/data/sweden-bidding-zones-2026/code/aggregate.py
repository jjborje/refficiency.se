"""Monthly and whole-period aggregates -> monthly.json, daily series -> daily.pkl."""
import json, os, sys
import pandas as pd
from load import *

os.makedirs(WORK, exist_ok=True)
SEK = rates(); rate = mon.map(SEK)
TW = lambda s: float(s.sum() * .25 / 1e6)
R, p, L = zone_files(), prices(), neighbour_load()
F = day_ahead_flows(R)

# ---------- what is missing, in hours per month
gaps = {}
def count(name, frame):
    n = frame.isna().groupby(mon).sum()
    for c in n:
        for m, q in n[c].items():
            if q: gaps[f"{name} {c}", int(m)] = q / 4
for z, d in R.items(): count(z, d.filter(regex="^(gen_total|load|export_|import_|price)"))
count("price", p); count("load", L); count("day-ahead flow", F)
for (what, m), h in sorted(gaps.items()): print(f"missing: {what}, {key(m)}: {h:g} h")
bad = sorted({(what, key(m)) for (what, m), h in gaps.items() if h > 0.1 * (mon == m).sum() / 4})
if bad: sys.exit("Stopped, more than 10 % of a month is missing: " + ", ".join(f"{w} {m}" for w, m in bad))

def agg(mask, label):
    A = {"label": label, "N": int(mask.sum()), "Z": {}, "X": {}, "I": {}, "P": {}, "WP": {}, "CI": {}}
    for z, d in R.items():
        dm = d[mask]; m = dm.load_MW.notna() & dm.price_EUR_MWh.notna()
        ps = dm.price_EUR_MWh * rate[mask]
        w = dm.load_MW[m]
        A["Z"][z] = dict(gen=TW(dm.gen_total_MW), load=TW(dm.load_MW), price=float(dm.price_EUR_MWh.mean()),
                         price_w=float((dm.price_EUR_MWh[m] * w).sum() / w.sum()),
                         price_sek=float(ps.mean()), price_w_sek=float((ps[m] * w).sum() / w.sum()))
    for b, (_, share) in BORDERS.items():
        a, n = ends(b); dm = R[a][mask]; o, i = TW(dm[f"export_{n}_MW"]), TW(dm[f"import_{n}_MW"])
        if b in INNER: A["I"][b] = dict(down=o, up=i, net=o - i)
        else: A["X"][b] = dict(out=o, inn=i, net=o - i)
        eur = income(p, F, b)[mask]
        A["CI"][b] = dict(share=share, total_MEUR=float(eur.sum() / 1e6), total_MSEK=float((eur * rate[mask]).sum() / 1e6),
                          svk_MSEK=float(share * (eur * rate[mask]).sum() / 1e6), sdac_TWh=TW(F[b][mask]))
    for n in NB:
        pm, lm = p[n][mask], L[n][mask]; m = pm.notna() & lm.notna()
        A["P"]["DE" if n == "DE-LU" else n] = float(pm.mean())
        A["WP"][n] = dict(simple=float(pm.mean()), weighted=float((pm[m] * lm[m]).sum() / lm[m].sum()))
    return A

OUT = {key(m): agg(mon == m, f"{EN[m]} {YEAR}") for m in MONTHS}
OUT[PERIOD] = agg(mon > 0, PERIOD_NAME)
OUT["_gaps"] = [[what, key(m), h] for (what, m), h in sorted(gaps.items())]
json.dump(OUT, open(os.path.join(WORK, "monthly.json"), "w"), ensure_ascii=False, indent=1)

# ---------- daily series
D = pd.DataFrame({z: p[z].groupby(day).mean() for z in ZONES})
for z in ZONES: D[z + "_sek"] = (p[z] * rate).groupby(day).mean()
svk = {b: BORDERS[b][1] * income(p, F, b).fillna(0) * rate / 1e6 for b in BORDERS}
D["svk_inner"] = sum(svk[b] for b in INNER).groupby(day).sum()
D["svk_inter"] = sum(svk[b] for b in BORDERS if b not in INNER).groupby(day).sum()
D.index = pd.to_datetime(D.index)
D.to_pickle(os.path.join(WORK, "daily.pkl"))

# ---------- checks and overview
total = lambda A: sum(v["svk_MSEK"] for v in A["CI"].values())
s = sum(total(OUT[key(m)]) for m in MONTHS)
assert abs(s - total(OUT[PERIOD])) < 0.01 and abs((D.svk_inner + D.svk_inter).sum() - s) < 0.01
for k in [key(m) for m in MONTHS] + [PERIOD]:
    A = OUT[k]
    print(f"{k:8} Svk {total(A):7,.0f} MSEK, inner {sum(A['CI'][b]['svk_MSEK'] for b in INNER):7,.0f} | EUR/MWh simple/weighted "
          + " ".join(f"{z} {A['Z'][z]['price']:.1f}/{A['Z'][z]['price_w']:.1f}" for z in ZONES))
print(f"{len(D)} days, lowest daily price {D[list(ZONES)].min().min():.1f} EUR/MWh. Flows before June: {EARLY if MONTHS[0] < JAO_FROM else 'not used'}")
