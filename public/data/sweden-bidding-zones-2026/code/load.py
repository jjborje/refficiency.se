"""Settings, input files and border definitions shared by the other scripts.

Paths and period come from environment variables, so nothing has to be edited here:
  BZ_DATA    folder with the output of entsoe_se_v2.bat and entsoe_jao.bat
  BZ_LOAD    folder with load_YYYY-MM.parquet, for months the CSV files don't cover (not needed for July-November)
  BZ_SITE    clone of refficiency.se, on a branch
  BZ_WORK    scratch folder for intermediate files and images
  BZ_RATES   the Riksbank's monthly average EUR/SEK (default: rates.csv next to this file)
  BZ_MONTHS  months in the period, default 7-11
  BZ_TABS    months that get a map tab of their own, default 7-11
  BZ_EARLY   day-ahead flows before JAO_FROM: physical, the net physical flows (not used for July-November)
"""
import calendar, csv, glob, os, re, sys, tempfile
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.getenv("BZ_DATA", os.path.join(HERE, "entsoe_output"))
LOAD = os.getenv("BZ_LOAD", os.path.join(HERE, "load"))
SITE = os.getenv("BZ_SITE", os.path.abspath(os.path.join(HERE, "../../../..")))
WORK = os.getenv("BZ_WORK", os.path.join(tempfile.gettempdir(), "bidding-zones"))
RATES = os.getenv("BZ_RATES", os.path.join(HERE, "rates.csv"))
EARLY = os.getenv("BZ_EARLY", "physical")
YEAR = 2026
JAO_FROM = 6            # JAO's border flows start on 21 May 2026, so June is the first whole month

def _months(name, default):
    a, b = os.getenv(name, default).split("-")
    return list(range(int(a), int(b) + 1))
MONTHS, TABS = _months("BZ_MONTHS", "7-11"), _months("BZ_TABS", "7-11")
FULL = MONTHS == list(range(1, 13))
key = lambda m: f"{YEAR}-{m:02d}"
PERIOD = str(YEAR) if FULL else f"{YEAR}-{MONTHS[0]:02d}_{MONTHS[-1]:02d}"
EN = {m: calendar.month_name[m] for m in range(1, 13)}
PERIOD_NAME = f"Full year {YEAR}" if FULL else f"{EN[MONTHS[0]]}–{EN[MONTHS[-1]]}"

ZONES = ("SE1", "SE2", "SE3", "SE4")
NB = ("NO1", "NO3", "NO4", "FI", "DK1", "DK2", "DE-LU", "PL", "LT")
INNER = ("SE1-SE2", "SE2-SE3", "SE3-SE4")
# border: (columns in JAO's file that add up to it, Svenska kraftnät's share of the income)
BORDERS = {
    "SE1-SE2": (("SE1_SE2",), 1.0), "SE2-SE3": (("SE2_SE3",), 1.0), "SE3-SE4": (("SE3_SE4", "SE3_SE3SWL"), 1.0),
    "SE1-FI": (("SE1_FI",), .5), "SE1-NO4": (("SE1_NO4",), .5),
    "SE2-NO3": (("SE2_NO3",), .5), "SE2-NO4": (("SE2_NO4",), .5), "SE3-NO1": (("SE3_NO1",), .5),
    "SE3-DK1": (("SE3_SE3KS",), .5), "SE3-FI": (("SE3_SE3FS",), .5), "SE4-DK2": (("SE4_DK2",), .5), "SE4-DE-LU": (("SE4_SE4BC",), 0.0),
    "SE4-PL": (("SE4_SE4SP",), .5), "SE4-LT": (("SE4_SE4NB",), .5)}
ends = lambda border: border.split("-", 1)

def time_grid(first=None, last=None):
    """Quarter-hours of the period in UTC. Months are Swedish local months."""
    first, last = first or MONTHS[0], last or MONTHS[-1]
    a = pd.Timestamp(year=YEAR, month=first, day=1, tz="Europe/Stockholm")
    b = pd.Timestamp(year=YEAR, month=last, day=1, tz="Europe/Stockholm") + pd.offsets.MonthBegin(1)
    return pd.date_range(a.tz_convert("UTC"), b.tz_convert("UTC"), freq="15min", inclusive="left")
grid = time_grid()
_local = grid.tz_convert("Europe/Stockholm")
mon, day = pd.Series(_local.month, index=grid), pd.Series(_local.date, index=grid)

def rates(required=True):
    """{month: EUR/SEK}. Stops if a month in the period has no rate."""
    with open(RATES, encoding="utf-8") as f:
        r = {int(x["month"][5:7]): float(x["eur_sek"]) for x in csv.DictReader(f) if x["eur_sek"].strip()}
    lacking = [key(m) for m in MONTHS if m not in r]
    if lacking and required:
        sys.exit(f"No EUR/SEK rate in {RATES} for {', '.join(lacking)}")
    return r

def _files(prefix):
    """Files named <prefix>_<start>_<end>.csv, without those that lie inside another one's period.
    Sorted so that the file that ends last comes last and wins where two overlap."""
    found = []
    for path in glob.glob(os.path.join(DATA, prefix + "_*.csv")):
        m = re.fullmatch(re.escape(prefix) + r"_(\d{8})_(\d{8})\.csv", os.path.basename(path))
        if m: found.append((m[2], m[1], path))
    keep = [x for x in found if not any(y[1] <= x[1] and x[0] <= y[0] and y[:2] != x[:2] for y in found)]
    return [path for _, _, path in sorted(keep)]

def table(prefix, time="utc_start"):
    """All files of one kind as one table on a UTC index, or None if there are none."""
    parts = []
    for path in _files(prefix):
        d = pd.read_csv(path)
        d.index = pd.to_datetime(d[time], utc=True)
        parts.append(d.drop(columns=[c for c in ("utc_start", "local_start", "dateTimeUtc") if c in d]))
    if not parts: return None
    d = pd.concat(parts)
    return d[~d.index.duplicated(keep="last")].sort_index()

def need(prefix, time="utc_start"):
    d = table(prefix, time)
    if d is None: sys.exit(f"No {prefix}_<start>_<end>.csv in {DATA}")
    return d.reindex(grid)

def prices():
    p = need("prices")
    return p.rename(columns=lambda c: c.replace("_EUR_MWh", ""))

def zone_files():
    return {z: need(z) for z in ZONES}

def neighbour_load():
    """MW per neighbouring zone. CSV files first, entsoe_year.py's Parquet files for the time they don't cover.
    Both hold the same ENTSO-E series: checked for July-November 2026, no difference."""
    csvs = table("load")
    parts = [] if csvs is None else [csvs.rename(columns=lambda c: c.replace("_MW", ""))[list(NB)]]
    names = {z: z.replace("-", "_") if z == "DE-LU" else z[:2] + "_" + z[2:] if z[-1].isdigit() else z for z in NB}
    for m in MONTHS:
        path = os.path.join(LOAD, f"load_{key(m)}.parquet")
        if os.path.exists(path):
            q = pd.read_parquet(path, columns=list(names.values())).astype("float64")
            parts.append(q.set_axis(list(NB), axis=1))
    if not parts: sys.exit(f"No load files in {DATA} or {LOAD}")
    d = pd.concat(parts)
    return d[~d.index.duplicated(keep="first")].reindex(grid)

def jao_flows():
    """Day-ahead flow per border from JAO, MW, positive from the first zone to the second."""
    f = need("jao_borderflow", "dateTimeUtc")
    # both parts of SE3-SE4 must be there, or the sum is missing
    return pd.DataFrame({b: f[["border_" + c for c in cols]].sum(axis=1, min_count=len(cols)) for b, (cols, _) in BORDERS.items()})

def physical_flows(R):
    """Net physical flow per border from the zone files, same sign as jao_flows()."""
    return pd.DataFrame({b: R[ends(b)[0]][f"export_{ends(b)[1]}_MW"] - R[ends(b)[0]][f"import_{ends(b)[1]}_MW"] for b in BORDERS})

def day_ahead_flows(R):
    """JAO from June, the source named in BZ_EARLY before that."""
    late = mon >= JAO_FROM
    if late.all(): return jao_flows()
    early = {"physical": lambda: physical_flows(R)}[EARLY]()
    if not late.any(): return early
    return early.where(~late, jao_flows())

def income(p, flow, border):
    """Congestion income per quarter-hour, EUR."""
    a, n = ends(border)
    return (p[n] - p[a]) * flow[border] * .25
