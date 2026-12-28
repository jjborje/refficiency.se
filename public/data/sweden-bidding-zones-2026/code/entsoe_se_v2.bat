@echo off & python -x "%~f0" %* & pause & exit /b
# ---------------------------------------------------------------------------
# entsoe_se.bat  -  ENTSO-E Transparency data per Swedish bidding zone
#
# Line 1 is cmd; python -x skips it and runs the rest as Python 3.8+.
# Standard library only (no pip installs).
#
# Usage:
#   double-click                      -> interactive prompts
#   entsoe_se.bat SE3,SE4 2026-09-01 2026-09-07
#   entsoe_se.bat --reset-key         -> re-enter API key
#
# v2 (2026-12-16): survives non-XML API responses (gzip, JSON errors,
#     timeouts): retries with backoff, then skips the 30-day piece with a
#     note instead of crashing. Skipped flows are left blank, not set to 0.
#
# Dates are Swedish local days (CET/CEST), end date inclusive.
# Output: entsoe_output\<ZONE>_<start>_<end>.csv next to this file,
#         15-min UTC grid, MW (average power) and EUR/MWh.
# ---------------------------------------------------------------------------
import sys, os, re, time, csv, io, zipfile, gzip, http.client
import urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, date, timedelta, timezone

API = "https://web-api.tp.entsoe.eu/api"
UTC = timezone.utc
Q = timedelta(minutes=15)
CHUNK_DAYS = 30

EIC = {
    "SE1": "10Y1001A1001A44P", "SE2": "10Y1001A1001A45N",
    "SE3": "10Y1001A1001A46L", "SE4": "10Y1001A1001A47J",
    "NO1": "10YNO-1--------2", "NO3": "10YNO-3--------J", "NO4": "10YNO-4--------9",
    "FI": "10YFI-1--------U", "DK1": "10YDK-1--------W", "DK2": "10YDK-2--------M",
    "DE-LU": "10Y1001A1001A82H", "PL": "10YPL-AREA-----S", "LT": "10YLT-1001A0008Q",
}
NEIGHBOURS = {
    "SE1": ["SE2", "FI", "NO4"],
    "SE2": ["SE1", "SE3", "NO3", "NO4"],
    "SE3": ["SE2", "SE4", "NO1", "DK1", "FI"],
    "SE4": ["SE3", "DK2", "DE-LU", "PL", "LT"],
}
PSR = {
    "B01": "biomass", "B02": "lignite", "B03": "coal_gas", "B04": "gas",
    "B05": "hard_coal", "B06": "oil", "B07": "oil_shale", "B08": "peat",
    "B09": "geothermal", "B10": "hydro_pumped", "B11": "hydro_ror",
    "B12": "hydro_reservoir", "B13": "marine", "B14": "nuclear",
    "B15": "other_renewable", "B16": "solar", "B17": "waste",
    "B18": "wind_offshore", "B19": "wind_onshore", "B20": "other",
    "B25": "storage",
}


class AuthError(Exception):
    pass


# ---------------------------------------------------------------- API key
def key_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "entsoe", "token.txt")


def get_key(reset=False):
    p = key_path()
    if not reset and os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            k = f.read().strip()
        if k:
            return k
    k = input("Paste ENTSO-E API key and press Enter: ").strip()
    if not k:
        sys.exit("No key given.")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(k)
    print(f"Key stored in {p}")
    return k


# ---------------------------------------------------------------- time
def _last_sunday(y, m):
    d = date(y, m, 31)
    return d - timedelta(days=(d.weekday() - 6) % 7)


def se_offset(t_utc):
    """CET/CEST offset (EU rule: switch at 01:00 UTC, last Sun Mar/Oct)."""
    s, e = _last_sunday(t_utc.year, 3), _last_sunday(t_utc.year, 10)
    s = datetime(s.year, s.month, s.day, 1, tzinfo=UTC)
    e = datetime(e.year, e.month, e.day, 1, tzinfo=UTC)
    return timedelta(hours=2) if s <= t_utc < e else timedelta(hours=1)


def local_midnight_utc(d):
    naive = datetime(d.year, d.month, d.day, tzinfo=UTC)
    return naive - se_offset(naive - timedelta(hours=1))


def local_str(t_utc):
    off = se_offset(t_utc)
    return (t_utc + off).strftime("%Y-%m-%d %H:%M") + f"+0{off.seconds // 3600}:00"


def parse_t(s):
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=UTC)
        except ValueError:
            pass
    raise ValueError(f"Unparseable time {s!r}")


def res_minutes(s):
    m = re.fullmatch(r"PT(\d+)M", s)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"PT(\d+)H", s)
    if m:
        return 60 * int(m.group(1))
    if s == "P1D":
        return 1440
    raise ValueError(f"Unknown resolution {s!r}")


# ---------------------------------------------------------------- HTTP/XML
RETRY_WAITS = (5, 15, 30, 60, 90)   # seconds between attempts on a bad response
MAX_SKIPS = 12                       # give up the whole run after this many skipped pieces
SKIPPED = {}                         # (documentType, in_Domain, out_Domain) -> pieces skipped
_skips_total = [0]


def _is_xml(b):
    return b.lstrip(b"\xef\xbb\xbf \t\r\n")[:1] == b"<"


def _decode(body, enc):
    if (enc or "").lower() == "gzip" or body[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(body)
        except OSError:
            pass
    return body


def _get(url):
    """One GET. Returns (http_status or None on network error, body bytes)."""
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, _decode(r.read(), r.headers.get("Content-Encoding"))
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise AuthError()
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, _decode(body, e.headers.get("Content-Encoding") if e.headers else None)
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        return None, repr(e).encode()


def _docs(status, body):
    """XML documents in a response, or None if it is not usable XML."""
    if status is None or status in (429, 500, 502, 503, 504):
        return None
    body = _decode(body, None)
    if body[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                docs = [z.read(n) for n in z.namelist()]
        except zipfile.BadZipFile:
            return None
        return docs if docs and all(_is_xml(d) for d in docs) else None
    return [body] if _is_xml(body) else None   # 200 data, or 400 Acknowledgement


def fetch(key, params):
    q = dict(params)
    q["securityToken"] = key
    url = API + "?" + urllib.parse.urlencode(q)
    last = ""
    for i, wait in enumerate((0,) + RETRY_WAITS):
        if wait:
            print(f"    bad response ({last}); retry {i}/{len(RETRY_WAITS)} in {wait} s")
            time.sleep(wait)
        status, body = _get(url)
        docs = _docs(status, body)
        if docs is not None:
            return docs
        if any(b < 9 or 13 < b < 32 for b in body[:80]):
            snippet = "binary " + body[:12].hex(" ")
        else:
            snippet = body[:80].decode("utf-8", "replace").replace(key, "***")
            snippet = re.sub(r"\s+", " ", snippet)
        last = (f"HTTP {status}" if status else "network error") + f": {snippet!r}"
    k = (params.get("documentType"), params.get("in_Domain"), params.get("out_Domain"))
    SKIPPED[k] = SKIPPED.get(k, 0) + 1
    _skips_total[0] += 1
    msg = (f"skipped {params.get('periodStart')}-{params.get('periodEnd')} "
           f"after {len(RETRY_WAITS) + 1} bad responses, last {last}")
    print("    " + msg)
    if _skips_total[0] > MAX_SKIPS:
        raise RuntimeError(f"More than {MAX_SKIPS} requests failed - the API seems "
                           "unavailable. Try again later.")
    ack = ("<Acknowledgement_MarketDocument><Reason><code>999</code><text>"
           + msg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
           + "</text></Reason></Acknowledgement_MarketDocument>")
    return [ack.encode("utf-8")]


def _ln(tag):
    return tag.rsplit("}", 1)[-1]


def _child(el, name):
    for c in el:
        if _ln(c.tag) == name:
            return c
    return None


def _text(el, name):
    c = _child(el, name)
    return c.text.strip() if c is not None and c.text else None


def parse_doc(xml_bytes):
    """Returns (ack_reason_or_None, [series]). series = dict with keys
    in, out, psr, periods=[(start, end, res_min, curve, {pos: value})]."""
    root = ET.fromstring(xml_bytes)
    if _ln(root.tag) == "Acknowledgement_MarketDocument":
        r = _child(root, "Reason")
        return (_text(r, "text") if r is not None else "unknown"), []
    out = []
    for ts in root.iter():
        if _ln(ts.tag) != "TimeSeries":
            continue
        psr_el = _child(ts, "MktPSRType")
        s = {
            "in": _text(ts, "in_Domain.mRID") or _text(ts, "inBiddingZone_Domain.mRID"),
            "out": _text(ts, "out_Domain.mRID") or _text(ts, "outBiddingZone_Domain.mRID"),
            "psr": _text(psr_el, "psrType") if psr_el is not None else None,
            "consumption": _text(ts, "outBiddingZone_Domain.mRID") is not None
                           and _text(ts, "inBiddingZone_Domain.mRID") is None,
            "periods": [],
        }
        curve = _text(ts, "curveType") or "A01"
        for p in ts:
            if _ln(p.tag) != "Period":
                continue
            ti = _child(p, "timeInterval")
            start, end = parse_t(_text(ti, "start")), parse_t(_text(ti, "end"))
            res = res_minutes(_text(p, "resolution"))
            pts = {}
            for pt in p:
                if _ln(pt.tag) != "Point":
                    continue
                v = _text(pt, "quantity") or _text(pt, "price.amount")
                if v is not None:
                    pts[int(_text(pt, "position"))] = float(v)
            s["periods"].append((start, end, res, curve, pts))
        out.append(s)
    return None, out


def expand(period, target, res_seen):
    """Put period values onto the 15-min grid in target {t: (res, value)}.
    Coarser values are repeated (valid for MW averages and EUR/MWh).
    Finer resolution wins where series overlap. A03 curves are forward-filled."""
    start, end, res, curve, pts = period
    if res < 15:
        return
    res_seen.add(res)
    step = timedelta(minutes=res)
    n = int((end - start) / step)
    last = None
    for pos in range(1, n + 1):
        if pos in pts:
            last = pts[pos]
        elif curve != "A03" or last is None:
            continue
        t0 = start + (pos - 1) * step
        for k in range(res // 15):
            t = t0 + k * Q
            prev = target.get(t)
            if prev is None or res <= prev[0]:
                target[t] = (res, last)


# ---------------------------------------------------------------- collection
def collect(key, zone, t0, t1):
    z = EIC[zone]
    SKIPPED.clear()
    cols = {}      # column name -> {t: (res, value)}
    res_by = {}    # column name -> set of resolutions seen
    notes = []

    def put(col, series):
        tgt = cols.setdefault(col, {})
        rs = res_by.setdefault(col, set())
        for p in series["periods"]:
            expand(p, tgt, rs)

    def run(label, params, handler):
        a = t0
        while a < t1:
            b = min(t1, a + timedelta(days=CHUNK_DAYS))
            prm = dict(params, periodStart=a.strftime("%Y%m%d%H%M"),
                       periodEnd=b.strftime("%Y%m%d%H%M"))
            for doc in fetch(key, prm):
                reason, series = parse_doc(doc)
                if reason and "No matching data" not in reason:
                    notes.append(f"{label} {a:%Y-%m-%d}: {reason}")
                for s in series:
                    handler(s)
            a = b
        print(f"  {zone} {label}: done")

    run("price", {"documentType": "A44", "in_Domain": z, "out_Domain": z,
                  "contract_MarketAgreement.type": "A01"},
        lambda s: put("price_EUR_MWh", s))
    run("load", {"documentType": "A65", "processType": "A16",
                 "outBiddingZone_Domain": z},
        lambda s: put("load_MW", s))

    def gen_handler(s):
        name = PSR.get(s["psr"], s["psr"] or "unknown")
        put(("cons_" if s["consumption"] else "gen_") + name + "_MW", s)
    run("generation", {"documentType": "A75", "processType": "A16",
                       "in_Domain": z}, gen_handler)

    for nb in NEIGHBOURS[zone]:
        n = EIC[nb]
        run(f"flow {nb}->{zone}", {"documentType": "A11", "in_Domain": z,
                                   "out_Domain": n},
            lambda s, nb=nb: put(f"import_{nb}_MW", s))
        run(f"flow {zone}->{nb}", {"documentType": "A11", "in_Domain": n,
                                   "out_Domain": z},
            lambda s, nb=nb: put(f"export_{nb}_MW", s))
    return cols, res_by, notes


# ---------------------------------------------------------------- assembly
def build(zone, cols, t0, t1):
    grid = []
    t = t0
    while t < t1:
        grid.append(t)
        t += Q

    def v(col, t):
        c = cols.get(col)
        if not c:
            return None
        x = c.get(t)
        return x[1] if x else None

    gen_cols = sorted(c for c in cols if c.startswith("gen_"))
    cons_cols = sorted(c for c in cols if c.startswith("cons_"))
    borders, dropped = [], []
    for nb in NEIGHBOURS[zone]:
        failed_req = (SKIPPED.get(("A11", EIC[zone], EIC[nb]))
                      or SKIPPED.get(("A11", EIC[nb], EIC[zone])))
        if cols.get(f"import_{nb}_MW") or cols.get(f"export_{nb}_MW") or failed_req:
            borders.append(nb)
        else:
            dropped.append(nb)
    flow_cols = [f"{d}_{nb}_MW" for nb in borders for d in ("import", "export")]
    zero_filled, failed = [], []
    for c in flow_cols:
        if cols.get(c):
            continue
        d, rest = c.split("_", 1)
        nb = rest[:-3]
        k = (("A11", EIC[zone], EIC[nb]) if d == "import"
             else ("A11", EIC[nb], EIC[zone]))
        if SKIPPED.get(k):
            failed.append(c)       # requests failed: leave blank, not 0
        else:
            zero_filled.append(c)  # one direction never reported: assume 0
            cols[c] = {t: (15, 0.0) for t in grid}

    header = (["utc_start", "local_start", "price_EUR_MWh", "load_MW"]
              + gen_cols + ["gen_total_MW"] + cons_cols + flow_cols
              + ["total_import_MW", "total_export_MW", "net_import_MW",
                 "net_import_SE_MW", "net_import_abroad_MW",
                 "balance_residual_MW"])
    rows, incomplete_ni = [], 0
    for t in grid:
        gens = [v(c, t) for c in gen_cols]
        gv = [x for x in gens if x is not None]
        gen_total = sum(gv) if gv else None
        cons = [v(c, t) for c in cons_cols]
        cons_total = sum(x for x in cons if x is not None)
        flows = [v(c, t) for c in flow_cols]
        if borders and all(x is not None for x in flows):
            imp_tot = sum(flows[0::2])
            exp_tot = sum(flows[1::2])
            net = imp_tot - exp_tot
            net_se = sum(flows[2 * i] - flows[2 * i + 1]
                         for i, nb in enumerate(borders) if nb.startswith("SE"))
            net_ab = net - net_se
        else:
            imp_tot = exp_tot = net = net_se = net_ab = None
            incomplete_ni += 1
        load = v("load_MW", t)
        resid = (gen_total - cons_total + net - load
                 if None not in (gen_total, net, load) else None)
        rows.append([t.strftime("%Y-%m-%dT%H:%MZ"), local_str(t),
                     v("price_EUR_MWh", t), load] + gens + [gen_total]
                    + cons + flows + [imp_tot, exp_tot, net, net_se, net_ab, resid])
    return (header, rows,
            dropped + [f"{c} (never reported, set to 0)" for c in zero_filled]
            + [f"{c} (requests failed, left blank)" for c in failed],
            incomplete_ni)


def summarise(zone, header, rows, res_by, dropped, incomplete_ni, notes):
    idx = {h: i for i, h in enumerate(header)}

    def energy(col):
        vals = [r[idx[col]] for r in rows if r[idx[col]] is not None]
        return sum(vals) * 0.25 / 1000, len(vals)  # GWh

    print(f"\n=== {zone}  ({len(rows)} quarter-hours) ===")
    pv = [r[idx["price_EUR_MWh"]] for r in rows if r[idx["price_EUR_MWh"]] is not None]
    if pv:
        print(f"  Avg price           {sum(pv) / len(pv):9.2f} EUR/MWh  ({len(pv)} intervals)")
    for col, lab in (("gen_total_MW", "Generation"), ("load_MW", "Load"),
                     ("total_import_MW", "Total import"),
                     ("total_export_MW", "Total export"),
                     ("net_import_MW", "Net import"),
                     ("net_import_SE_MW", "  from SE zones"),
                     ("net_import_abroad_MW", "  from abroad"),
                     ("balance_residual_MW", "Residual")):
        e, n = energy(col)
        print(f"  {lab:<19} {e:9.2f} GWh      ({n} intervals)")
    coarse = sorted(f"{c} ({'/'.join(str(x) for x in sorted(r))} min)"
                    for c, r in res_by.items() if r and max(r) > 15)
    if coarse:
        print("  Upsampled to 15 min (source coarser):")
        for c in coarse:
            print("    " + c)
    if dropped:
        print("  Flow gaps: " + "; ".join(dropped)
              + "  (borders without any data are excluded from net import)")
    if incomplete_ni:
        print(f"  Net import blank in {incomplete_ni} intervals (missing border data)")
    for n in notes:
        print("  API note: " + n)


# ---------------------------------------------------------------- main
def ask(prompt, default=None):
    s = input(prompt).strip()
    return s or default


def parse_zones(s):
    s = (s or "ALL").upper().replace(" ", "").replace(":", "")
    if s == "ALL":
        return list(NEIGHBOURS)
    zs = []
    for z in s.split(","):
        z = z if z.startswith("SE") else "SE" + z
        if z not in NEIGHBOURS:
            sys.exit(f"Unknown zone {z!r}. Use SE1-SE4 or ALL.")
        zs.append(z)
    return zs


def main():
    args = sys.argv[1:]
    reset = "--reset-key" in args
    args = [a for a in args if a != "--reset-key"]
    key = get_key(reset)

    if len(args) >= 2:
        zones = parse_zones(args[0])
        d0 = date.fromisoformat(args[1])
        d1 = date.fromisoformat(args[2]) if len(args) > 2 else d0
    else:
        zones = parse_zones(ask("Zones (e.g. SE3 or SE1,SE4, or ALL) [ALL]: "))
        d0 = date.fromisoformat(ask("Start date YYYY-MM-DD (local): "))
        d1 = date.fromisoformat(ask("End date YYYY-MM-DD, inclusive [= start]: ",
                                    d0.isoformat()))
    if d1 < d0:
        sys.exit("End date before start date.")
    t0, t1 = local_midnight_utc(d0), local_midnight_utc(d1 + timedelta(days=1))

    outdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "entsoe_output")
    os.makedirs(outdir, exist_ok=True)
    print(f"\nPeriod {d0} .. {d1} local = {t0:%Y-%m-%d %H:%M} .. {t1:%Y-%m-%d %H:%M} UTC")

    for zone in zones:
        try:
            cols, res_by, notes = collect(key, zone, t0, t1)
        except AuthError:
            try:
                os.remove(key_path())
            except OSError:
                pass
            sys.exit("401 Unauthorized: key rejected and removed. Run again to re-enter.")
        except RuntimeError as e:
            sys.exit(f"{zone}: {e} Zones finished before this one are saved.")
        header, rows, dropped, inc = build(zone, cols, t0, t1)
        fn = os.path.join(outdir, f"{zone}_{d0:%Y%m%d}_{d1:%Y%m%d}.csv")
        with open(fn, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows([["" if x is None else (round(x, 3) if isinstance(x, float) else x)
                          for x in r] for r in rows])
        summarise(zone, header, rows, res_by, dropped, inc, notes)
        print(f"  -> {fn}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted.")
