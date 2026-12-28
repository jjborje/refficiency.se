"""Controlled rounding: every zone balances exactly at the shown resolution.
P - F - sum(net out) - D = 0 per zone, out - in = net per arrow, sum(D) = rounded national residual.
Each shown value is the floor or ceiling of the true value. S = units per TWh (1000 -> GWh, 10 -> 0.1 TWh)."""
import math, itertools
ZONES = ["SE1", "SE2", "SE3", "SE4"]
def controlled_round(A, S):
    Z, X, I = A["Z"], A["X"], A["I"]
    cand = lambda v: sorted({math.floor(round(v * S, 6)), math.ceil(round(v * S, 6))})
    std = lambda v: int(math.floor(v * S + 0.5)) if v >= 0 else -int(math.floor(-v * S + 0.5))
    AR = {k: (k.split("-")[0], k.split("-")[1], v["net"]) for k, v in I.items()}
    AR.update({k: (k.split("-", 1)[0], None, v["net"]) for k, v in X.items()})
    def outflow(z, net): return sum((net[k] if a == z else 0) - (net[k] if b == z else 0) for k, (a, b, _) in AR.items())
    tD = {z: Z[z]["gen"] - Z[z]["load"] - sum((v[2] if v[0] == z else -v[2] if v[1] == z else 0) for v in AR.values()) for z in ZONES}
    Dtot = std(sum(tD.values()))
    def solve(net):
        per = {}
        for z in ZONES:
            opts = [(abs(p - Z[z]["gen"] * S) + abs(f - Z[z]["load"] * S) + abs(d - tD[z] * S), p, f, d)
                    for p, f, d in itertools.product(cand(Z[z]["gen"]), cand(Z[z]["load"]), cand(tD[z])) if p - f - outflow(z, net) - d == 0]
            if not opts: return None
            per[z] = opts
        best = None
        for combo in itertools.product(*(per[z] for z in ZONES)):
            if sum(c[3] for c in combo) != Dtot: continue
            dev = sum(c[0] for c in combo)
            if best is None or dev < best[0]: best = (dev, combo)
        return best
    net = {k: std(v[2]) for k, v in AR.items()}; best = solve(net)
    if best is None:
        for k in AR:
            for alt in cand(AR[k][2]):
                if alt == net[k]: continue
                trial = dict(net); trial[k] = alt; b = solve(trial)
                if b and (best is None or b[0] < best[0]): best, nbest = b, trial
        net = nbest
    assert best, "no consistent rounding"
    def gross(o, i, n):
        opts = [(abs(a - o * S) + abs(a - n - i * S), a, a - n) for a in cand(o) + cand(i + n / S) if a - n >= 0]
        return min(opts)[1:]
    out = {"zone": {}, "arrow": {}, "S": S, "Dtot": Dtot / S, "trueD": tD}
    for z, (dev, p, f, d) in zip(ZONES, best[1]):
        out["zone"][z] = dict(gen=p, load=f, bal=p - f, diff=d)          # integers in units of 1/S TWh
    for k, (a, b, v) in AR.items():
        src = I.get(k) or X.get(k); o, i = (src["down"], src["up"]) if k in I else (src["out"], src["inn"])
        go, gi = gross(o, i, net[k]); out["arrow"][k] = dict(net=net[k], out=go, inn=gi)
    for z in ZONES:  # verify
        q = out["zone"][z]; assert q["gen"] - q["load"] - outflow(z, net) - q["diff"] == 0
    assert sum(out["zone"][z]["diff"] for z in ZONES) == Dtot
    for k, q in out["arrow"].items(): assert q["out"] - q["inn"] == q["net"]
    return out
