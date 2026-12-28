@echo off & python -x "%~f0" %* & pause & exit /b
# ---------------------------------------------------------------------------
# entsoe_jao.bat  -  day-ahead prices and actual consumption for SE and
#                    neighbouring zones (ENTSO-E) plus binding flow-based
#                    constraints, net positions and SDAC border flows (JAO)
#
# Line 1 is cmd; python -x skips it and runs the rest as Python 3.8+.
# Standard library only. Uses the same ENTSO-E key as entsoe_se.bat.
#
# Usage (in PowerShell, prefix with .\):
#   entsoe_jao.bat 2026-01-01 2026-11-30              everything
#   entsoe_jao.bat 2026-01-01 2026-11-30 --jao-only
#   entsoe_jao.bat 2026-01-01 2026-11-30 --prices-only
#   entsoe_jao.bat 2026-07-01 2026-11-30 --load-only
#
# Dates are Swedish local days, end date inclusive.
# Output in entsoe_output\ next to this file:
#   prices_<start>_<end>.csv            day-ahead EUR/MWh on a 15-min UTC grid
#   load_<start>_<end>.csv              actual total load (A65) in MW, same grid
#   jao_binding_<start>_<end>.jsonl.gz  one line per binding constraint and
#                                       MTU: name, TSO, shadow price, RAM,
#                                       flow and zone-to-slack PTDFs
#   jao_netpos_<start>_<end>.csv        SDAC net position per hub (MW, + = export)
#   jao_borderflow_<start>_<end>.csv    SDAC commercial exchange per border (MW)
# ---------------------------------------------------------------------------
import sys, os, re, time, csv, io, zipfile, gzip, http.client, json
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


# ---------------------------------------------------------------- prices
PRICE_ZONES = ["SE1", "SE2", "SE3", "SE4", "NO1", "NO3", "NO4", "FI",
               "DK1", "DK2", "DE-LU", "PL", "LT"]


def price_series(key, zone, t0, t1, notes):
    z = EIC[zone]
    tgt, rs = {}, set()
    a = t0
    while a < t1:
        b = min(t1, a + timedelta(days=CHUNK_DAYS))
        prm = {"documentType": "A44", "in_Domain": z, "out_Domain": z,
               "contract_MarketAgreement.type": "A01",
               "periodStart": a.strftime("%Y%m%d%H%M"),
               "periodEnd": b.strftime("%Y%m%d%H%M")}
        for doc in fetch(key, prm):
            reason, series = parse_doc(doc)
            if reason and "No matching data" not in reason:
                notes.append(f"price {zone} {a:%Y-%m-%d}: {reason}")
            for s in series:
                for p in s["periods"]:
                    expand(p, tgt, rs)
        a = b
    print(f"  price {zone}: {len(tgt)} quarter-hours")
    return tgt


def load_series(key, zone, t0, t1, notes):
    """Actual total load (A65, realised A16) in MW on the 15-min grid."""
    z = EIC[zone]
    tgt, rs = {}, set()
    a = t0
    while a < t1:
        b = min(t1, a + timedelta(days=CHUNK_DAYS))
        prm = {"documentType": "A65", "processType": "A16", "outBiddingZone_Domain": z,
               "periodStart": a.strftime("%Y%m%d%H%M"),
               "periodEnd": b.strftime("%Y%m%d%H%M")}
        for doc in fetch(key, prm):
            reason, series = parse_doc(doc)
            if reason and "No matching data" not in reason:
                notes.append(f"load {zone} {a:%Y-%m-%d}: {reason}")
            for s in series:
                for p in s["periods"]:
                    expand(p, tgt, rs)
        a = b
    print(f"  load {zone}: {len(tgt)} quarter-hours, resolution {sorted(rs)} min")
    return tgt


def zone_table(kind, fetcher, key, t0, t1, fn, unit):
    """Fetch one series per zone and write them on the 15-min grid."""
    notes, cols = [], {}
    for z in PRICE_ZONES:
        try:
            cols[z] = fetcher(key, z, t0, t1, notes)
        except AuthError:
            try:
                os.remove(key_path())
            except OSError:
                pass
            sys.exit("401 Unauthorized: key rejected and removed. Run again to re-enter.")
        except RuntimeError as e:
            sys.exit(f"{kind} {z}: {e}")
    grid, t = [], t0
    while t < t1:
        grid.append(t)
        t += Q
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["utc_start", "local_start"] + [f"{z}_{unit}" for z in PRICE_ZONES])
        for t in grid:
            w.writerow([t.strftime("%Y-%m-%dT%H:%MZ"), local_str(t)]
                       + ["" if cols[z].get(t) is None else round(cols[z][t][1], 3)
                          for z in PRICE_ZONES])
    print(f"  -> {fn}")
    for z in PRICE_ZONES:
        miss = sum(1 for t in grid if t not in cols[z])
        if miss:
            print(f"  note: {z} {kind} missing in {miss} quarter-hours")
    for n_ in notes:
        print("  API note: " + n_)


# ---------------------------------------------------------------- JAO
JAO = "https://publicationtool.jao.eu/nordic/api/data/fbDomainShadowPrice"
JAO_TAKE = 5000
JAO_KEEP = ["dateTimeUtc", "cnecName", "cnecType", "cneType", "tso",
            "biddingZoneFrom", "biddingZoneTo", "contName", "shadowPrice",
            "ram", "flowFb", "fmax", "frm", "fref", "fall", "amr", "aac", "iva"]


def _jao_get(url, params):
    """GET a JAO API URL. Returns (status, json) - json is None on failure.
    Retries on network errors, 429/5xx and non-JSON answers; not on 400."""
    full = url + "?" + urllib.parse.urlencode(params)
    last, status = "", None
    for i, wait in enumerate((0,) + RETRY_WAITS):
        if wait:
            print(f"    JAO bad response ({last}); retry {i}/{len(RETRY_WAITS)} in {wait} s")
            time.sleep(wait)
        req = urllib.request.Request(full, headers={
            "Accept-Encoding": "gzip", "Accept": "application/json",
            "User-Agent": "entsoe_jao.bat (python urllib)"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                status, body = r.status, _decode(r.read(), r.headers.get("Content-Encoding"))
        except urllib.error.HTTPError as e:
            try:
                body = e.read()
            except Exception:
                body = b""
            status = e.code
        except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
            status, body = None, repr(e).encode()
        if status == 200:
            try:
                j = json.loads(body)
                if isinstance(j, dict) and isinstance(j.get("data"), list):
                    return 200, j
            except ValueError:
                pass
        snippet = re.sub(r"\s+", " ", body[:80].decode("utf-8", "replace"))
        last = (f"HTTP {status}" if status else "network error") + f": {snippet!r}"
        if status == 400:
            return 400, None
    print(f"    JAO gave up: {last}")
    return status, None


def jao_window(t_a, t_b):
    """Binding CNECs (shadow price set) for MTUs in [t_a, t_b); None if it failed."""
    base = {"FromUtc": t_a.isoformat(), "ToUtc": t_b.isoformat(),
            "Filter": json.dumps({"hasShadowPrice": True})}
    out, skip, take = [], 0, JAO_TAKE
    while True:
        _, j = _jao_get(JAO, dict(base, Skip=skip, Take=take))
        if j is None:
            return None
        out += j["data"]
        total = j.get("totalRowsWithFilter")
        skip += take
        if not j["data"] or total is None or skip >= total:
            # JAO's ToUtc is inclusive: drop the next day's first MTU
            return [r for r in out if r.get("dateTimeUtc")
                    and t_a <= parse_t(r["dateTimeUtc"]) < t_b]


def fetch_jao(d0, d1, fn):
    n, failed, agg = 0, [], {}
    with gzip.open(fn, "wt", encoding="utf-8", newline="\n") as f:
        d = d0
        while d <= d1:
            recs = jao_window(local_midnight_utc(d), local_midnight_utc(d + timedelta(days=1)))
            if recs is None:
                failed.append(d.isoformat())
                print(f"  JAO {d}: FAILED")
            else:
                for r in recs:
                    keep = {k: r.get(k) for k in JAO_KEEP}
                    keep.update({k: v for k, v in r.items() if k.startswith("ptdf_")})
                    f.write(json.dumps(keep, ensure_ascii=False) + "\n")
                    c = agg.setdefault(r.get("cnecName") or "?", [0, 0.0])
                    c[0] += 1
                    c[1] += abs(r.get("shadowPrice") or 0.0)
                n += len(recs)
                print(f"  JAO {d}: {len(recs)} binding constraint-MTUs")
            d += timedelta(days=1)
    print(f"\n  JAO total: {n} binding constraint-MTUs -> {fn}")
    if failed:
        print("  JAO days that failed (re-run just these): " + ", ".join(failed))
    top = sorted(agg.items(), key=lambda kv: -kv[1][1])[:12]
    print("  Most important constraints (sum of shadow prices over MTUs):")
    for name, (cnt, s) in top:
        print(f"    {name[:60]:60s} {cnt:6d} MTUs  sum {s:12.0f}")


JAO_BASE = "https://publicationtool.jao.eu/nordic/api/data/"


def _jao_days(endpoint, d_a, d_b):
    """Records for local days d_a..d_b (at most 2 days per JAO request)."""
    a = local_midnight_utc(d_a)
    b = local_midnight_utc(d_b + timedelta(days=1)) - timedelta(minutes=1)
    status, j = _jao_get(JAO_BASE + endpoint, {
        "FromUTC": a.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "ToUTC": b.strftime("%Y-%m-%dT%H:%M:%S.000Z")})
    if j is None and status == 400 and d_b > d_a:   # "Invalid date range" at DST changes
        r1, r2 = _jao_days(endpoint, d_a, d_a), _jao_days(endpoint, d_b, d_b)
        return None if r1 is None or r2 is None else r1 + r2
    return None if j is None else j["data"]


def fetch_jao_series(endpoint, d0, d1, fn):
    recs, failed = {}, []
    d = d0
    while d <= d1:
        e = min(d + timedelta(days=1), d1)
        data = _jao_days(endpoint, d, e)
        if data is None:
            failed.append(f"{d}..{e}")
        else:
            for r in data:
                t = r.get("dateTimeUtc")
                if t:
                    recs[t] = {k: v for k, v in r.items() if k not in ("id", "lastModifiedOn")}
        d = e + timedelta(days=1)
    cols = sorted({k for r in recs.values() for k in r if k != "dateTimeUtc"})
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dateTimeUtc"] + cols)
        for t in sorted(recs):
            w.writerow([t] + ["" if recs[t].get(c) is None else recs[t][c] for c in cols])
    print(f"  JAO {endpoint}: {len(recs)} MTUs -> {fn}")
    if failed:
        print(f"  JAO {endpoint} failed for: " + ", ".join(failed))


# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    reset = "--reset-key" in args
    jao_only = "--jao-only" in args
    prices_only = "--prices-only" in args
    load_only = "--load-only" in args
    args = [a for a in args if not a.startswith("--")]
    if len(args) >= 2:
        d0, d1 = date.fromisoformat(args[0]), date.fromisoformat(args[1])
    else:
        d0 = date.fromisoformat(input("Start date YYYY-MM-DD (local): ").strip())
        d1 = date.fromisoformat(input("End date YYYY-MM-DD, inclusive: ").strip())
    if d1 < d0:
        sys.exit("End date before start date.")
    t0, t1 = local_midnight_utc(d0), local_midnight_utc(d1 + timedelta(days=1))
    outdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "entsoe_output")
    os.makedirs(outdir, exist_ok=True)
    tag = f"{d0:%Y%m%d}_{d1:%Y%m%d}"
    print(f"\nPeriod {d0} .. {d1} local = {t0:%Y-%m-%d %H:%M} .. {t1:%Y-%m-%d %H:%M} UTC")

    key = get_key(reset) if not jao_only else None
    if not (jao_only or load_only):
        print("\nENTSO-E: day-ahead prices")
        zone_table("price", price_series, key, t0, t1, os.path.join(outdir, f"prices_{tag}.csv"), "EUR_MWh")

    if not (jao_only or prices_only):
        print("\nENTSO-E: actual total load")
        zone_table("load", load_series, key, t0, t1, os.path.join(outdir, f"load_{tag}.csv"), "MW")

    if not (prices_only or load_only):
        print("\nJAO Nordic: binding flow-based constraints per day")
        fetch_jao(d0, d1, os.path.join(outdir, f"jao_binding_{tag}.jsonl.gz"))
        print("\nJAO Nordic: net positions and SDAC border flows")
        fetch_jao_series("netPos", d0, d1, os.path.join(outdir, f"jao_netpos_{tag}.csv"))
        fetch_jao_series("borderFlowSDAC", d0, d1, os.path.join(outdir, f"jao_borderflow_{tag}.csv"))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted.")
