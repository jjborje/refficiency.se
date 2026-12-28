"""Builds the files in this folder that the dashboard reads (.json) and that readers download (.csv) from the results of estimate.py.
Usage: python3 -I export.py <out_dir of estimate.py> <folder for the files>
One sector allocation feeds the By sector chart, the sector x country matrix, the KPI cards and the waste benchmark:
E-PRTR facilities by main activity; biomass plants without E-PRTR CO2 under power & heat, except the energy plants of
pulp, paper and wood mills (MILL_PLANTS) under pulp, paper & wood; incinerators without CO2 data under waste incineration;
countries with no data for a year use their latest reported year, split by sector as reported then."""
import sys, json, math, pandas as pd, numpy as np
W, O = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'
res = pd.read_pickle(W+'results.pkl'); fac, lu, wu, cyt, DON, DON_NN = res['central']
def clean(v):
    if isinstance(v, (float, np.floating)):
        return None if (math.isnan(v) or math.isinf(v)) else round(float(v), 4)
    if isinstance(v, (np.integer,)): return int(v)
    return v
def dump(name, df):
    rows = [{k: clean(v) for k,v in r.items()} for r in df.to_dict('records')]
    with open(O+name+'.json', 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',',':')) for r in rows) + '\n]\n')
    print(name+'.json', len(rows), 'rows')
def dump_csv(name, df):
    df = df.copy()
    for k in df.select_dtypes('float'): df[k] = df[k].round(4)
    df.to_csv(O+name+'.csv', index=False, encoding='utf-8-sig', lineterminator='\n')
    print(name+'.csv', len(df), 'rows')
SHOWN = [2022, 2024]   # years with a breakdown by sector, method, facility and plant
SECT = ['Pulp, paper & wood','Power & heat','Waste incineration','Cement & lime','Other']
def sector(act, wte):
    act = str(act)
    if act.startswith('6('): return 'Pulp, paper & wood'
    if act == '5(b)' or wte: return 'Waste incineration'
    if act == '1(c)': return 'Power & heat'
    if act.startswith('3('): return 'Cement & lime'
    return 'Other'
# combustion plants with no CO2 in E-PRTR that are the energy plants of pulp, paper or wood-product mills (identified by site):
MILL_PLANTS = [('Germany','lcpCity','Rosenthal am Rennsteig'),   # Mercer Rosenthal pulp mill
               ('Germany','lcpName','Heizkraftwerk Sappi'),      # Sappi Ehingen
               ('Finland','lcpCity','Kemi'),                     # Metsä Fibre Kemi
               ('Finland','lcpCity','Rautjärvi'),                # Metsä Board Simpele mill
               ('France','lcpName','GASCOGNE PAPIER'),           # Mimizan
               ('France','lcpName','LA ROCHETTE CARTONBOARD'),
               ('Spain','lcpName','TABLEROS LOS'),               # Tableros Losán, Soria (panels)
               ('Slovenia','lcpName','VIPAP'),                   # Vipap Videm Krško
               ('Lithuania','lcpName','UAB „Ikea Industry')]     # Kazlų Rūda wood products
def mill(L):
    m = pd.Series(False, index=L.index)
    for (cc, fld, val) in MILL_PLANTS: m |= (L.countryName == cc) & L[fld].astype(str).str.startswith(val)
    return m
def mgroup(m):
    if m.startswith('reported split'): return 'Reported split'
    if m.startswith('systematic'): return 'Reported split'
    if m.startswith('LCP fuel'): return 'Plant fuel data'
    if 'waste' in m: return 'Waste share 52 %'
    if m.startswith('own split'): return 'Own split, other year'
    if m.startswith('activity donor'): return 'Sector share'
    if m.startswith('excluded'): return 'Excluded'
    return 'Other'
PLAIN = {'reported split':'Reported split', 'systematic reporter, split missing => biogenic':'No split in a country that reports splits: treated as biogenic',
         'activity donor share':'Sector share from reporting facilities', 'own split from another year':'Own reported split from another year',
         'waste default share':'Waste default 52 % biogenic', 'CHP with waste line: half waste share':'CHP with waste line: 26 % of total',
         'site with waste line: half waste share':'Site with waste line: 26 % of total'}
def plain(m):
    sfx = ' (reported total replaced: outlier)' if 'outlier' in m else ''
    m = m.replace(' [reported total replaced: outlier]', '')
    for k,v in PLAIN.items():
        if m.startswith(k): return v + (' (reported split implausible)' if 'split implausible' in m else '') + sfx
    m = m.replace('LCP fuel data','Plant fuel data').replace('LCP fuel','Plant fuel data')
    return m[0].upper()+m[1:]+sfx
carried = cyt[cyt.source_year!=cyt.reportingYear]
fac = fac.copy(); fac['sector'] = [sector(a,w) for a,w in zip(fac.EPRTRAnnexIMainActivity, fac.is_wte)]
repcy = set(zip(fac.countryName, fac.reportingYear))
lu = lu[[ (c,y) in repcy for c,y in zip(lu.countryName, lu.reportingYear)]].copy()
wu = wu[[ (c,y) in repcy for c,y in zip(wu.countryName, wu.reportingYear)]].copy()
lu['sector'] = np.where(mill(lu), 'Pulp, paper & wood', 'Power & heat'); wu['sector'] = 'Waste incineration'
# ---- sector allocation for every country-year (kt): E-PRTR facilities / plants without E-PRTR CO2 / indicative incinerators
key = ['countryName','reportingYear','sector']
comp = pd.concat([fac.groupby(key).bio.sum().rename('facility'), lu.groupby(key).bio.sum().rename('plants'),
                  wu.groupby(key).bio.sum().rename('incin')], axis=1).fillna(0.0).reset_index().rename(columns={'reportingYear':'source_year'})
AL = cyt[['countryName','reportingYear','source_year']].rename(columns={'reportingYear':'year'}).astype({'year':int,'source_year':int})
AL = AL.merge(comp, on=['countryName','source_year'], how='left').dropna(subset=['sector']).fillna({'facility':0.0,'plants':0.0,'incin':0.0})
AL['total'] = AL.facility + AL.plants + AL.incin
AL['carried'] = np.where(AL.source_year != AL.year, AL.total, 0.0)
chk = AL.groupby(['year','countryName']).total.sum()
for r in cyt.itertuples():
    assert abs(chk.get((int(r.reportingYear), r.countryName), 0.0) - r.bio_total) < 1e-6, (r.reportingYear, r.countryName, r.bio_total)
# ---- yearly
lo, hi = res['low'][3], res['high'][3]
y = cyt.groupby('reportingYear')[['bio_fac','bio_lcp_unlinked','bio_wi_unlinked','bio_core','bio_total']].sum()/1e3
y['low_total_Mt'] = lo.groupby('reportingYear').bio_total.sum()/1e3; y['high_total_Mt'] = hi.groupby('reportingYear').bio_total.sum()/1e3
y['countries_carried_forward'] = [', '.join(f"{r.countryName} ({int(r.source_year)})" for r in carried[carried.reportingYear==yr].itertuples()) or 'none' for yr in y.index]
y['n_carried'] = [int((carried.reportingYear==yr).sum()) for yr in y.index]
y['carried_Mt'] = [carried[carried.reportingYear==yr].bio_total.sum()/1e3 for yr in y.index]
rep = fac[fac.method.str.startswith('reported split')|fac.method.str.startswith('systematic')].groupby('reportingYear').bio.sum()/1e3
y['reported_Mt'] = rep; y['reported_share_pct'] = 100*y.reported_Mt/(y.bio_total - y.carried_Mt)
y = y.reset_index().rename(columns={'reportingYear':'year','bio_fac':'facility_Mt','bio_lcp_unlinked':'plants_not_linked_Mt','bio_wi_unlinked':'incinerators_indicative_Mt','bio_core':'core_Mt','bio_total':'total_Mt'})
dump('yearly', y[['year','facility_Mt','plants_not_linked_Mt','incinerators_indicative_Mt','total_Mt','low_total_Mt','high_total_Mt','countries_carried_forward','n_carried']])
# ---- country (all years)
c = cyt.rename(columns={'reportingYear':'year','countryName':'country'}).copy()
c = c.assign(eprtr_co2_Mt=c.co2_tot/1e3, facility_Mt=c.bio_fac/1e3, plants_not_linked_Mt=c.bio_lcp_unlinked/1e3, incinerators_indicative_Mt=c.bio_wi_unlinked/1e3, total_Mt=c.bio_total/1e3, source_year=c.source_year.astype(int))
c['row_id'] = c.year.astype(str)+'-'+c.country
dump('country', c[['row_id','year','country','source_year','eprtr_co2_Mt','facility_Mt','plants_not_linked_Mt','incinerators_indicative_Mt','total_Mt']])
# ---- sector by year (all years), from the allocation
cat_df = AL.groupby(['year','sector'])[['total','facility','plants','incin','carried']].sum().div(1e3)
cat_df = cat_df.reindex(pd.MultiIndex.from_product([sorted(AL.year.unique()), SECT], names=['year','sector']), fill_value=0.0).reset_index()
cat_df.columns = ['year','sector','bio_Mt','facility_Mt','plants_not_linked_Mt','incinerators_indicative_Mt','carried_forward_Mt']
cat_df['share_pct'] = 100*cat_df.bio_Mt/cat_df.groupby('year').bio_Mt.transform('sum')
cat_df['row_id'] = cat_df.year.astype(str)+'-'+cat_df.sector
dump('category', cat_df[cat_df.year.isin(SHOWN)][['row_id','year','sector','bio_Mt','facility_Mt','plants_not_linked_Mt','incinerators_indicative_Mt','carried_forward_Mt','share_pct']])
# ---- method (2017-2024), carried-forward countries as own row
meth = []
for yr in sorted(fac.reportingYear.unique()):
    f = fac[(fac.reportingYear==yr)].copy(); f['mg'] = f.method.map(mgroup)
    cf = carried[carried.reportingYear==yr].bio_total.sum()/1e3
    for k,v in (f.groupby('mg').bio.sum()/1e3).items():
        if v>0: meth.append((yr,k,v))
    meth.append((yr,'Plant fuel data, not linked', lu[lu.reportingYear==yr].bio.sum()/1e3))
    meth.append((yr,'Incinerator capacity (indicative)', wu[wu.reportingYear==yr].bio.sum()/1e3))
    if cf: meth.append((yr,'Carried forward', cf))
m_df = pd.DataFrame(meth, columns=['year','method','bio_Mt']); m_df['row_id'] = m_df.year.astype(str)+'-'+m_df.method
m_df['share_pct'] = 100*m_df.bio_Mt/m_df.groupby('year').bio_Mt.transform('sum')
dump('method', m_df[m_df.year.isin(SHOWN)][['row_id','year','method','bio_Mt','share_pct']])
# ---- sector x country matrix (2022, 2024), from the allocation, with country and EEA totals
mrows = []
for Y in SHOWN:
    for r in cyt[cyt.reportingYear==Y].itertuples():
        C, S = r.countryName, int(r.source_year); a = AL[(AL.year==Y)&(AL.countryName==C)].set_index('sector'); t = ad = 0.0
        for s in SECT:
            v = a.total.get(s, 0.0)/1e3; d = (a.plants.get(s, 0.0) + a.incin.get(s, 0.0))/1e3; t += v; ad += d
            mrows.append(dict(year=Y, country=C, source_year=S, sector=s, bio_Mt=v, addon_Mt=d))
        mrows.append(dict(year=Y, country=C, source_year=S, sector='Total', bio_Mt=t, addon_Mt=ad))
M = pd.DataFrame(mrows)
eea = M.groupby(['year','sector']).agg(bio_Mt=('bio_Mt','sum'), addon_Mt=('addon_Mt','sum')).reset_index().assign(country='EEA'); eea['source_year'] = eea.year
M = pd.concat([M, eea], ignore_index=True)
ct = M[M.sector=='Total'].set_index(['year','country']).bio_Mt; st = M[M.country=='EEA'].set_index(['year','sector']).bio_Mt
M['share_of_country_pct'] = [100*v/ct[(y_,c_)] if ct[(y_,c_)]>0 else None for y_,c_,v in zip(M.year, M.country, M.bio_Mt)]
M['share_of_sector_pct'] = [100*v/st[(y_,s_)] if st[(y_,s_)]>0 else None for y_,s_,v in zip(M.year, M.sector, M.bio_Mt)]
M['row_id'] = M.year.astype(str)+'-'+M.country+'-'+M.sector
dump('matrix', M[['row_id','year','country','source_year','sector','bio_Mt','addon_Mt','share_of_country_pct','share_of_sector_pct']])
# ---- facilities (2022, 2024; biogenic >= 1 kt)
F = fac[fac.reportingYear.isin(SHOWN) & (fac.bio>=1)].copy()
F['method_plain'] = F.method.map(plain)
F = F.sort_values(['reportingYear','bio'], ascending=[True,False])
F['row_id'] = F.reportingYear.astype(str)+'-'+(F.groupby('reportingYear').cumcount()+1).astype(str)
F = F.drop(columns='method').rename(columns={'reportingYear':'year','countryName':'country','facilityName':'facility','EPRTRAnnexIMainActivity':'activity','tot':'co2_total_kt','excl':'co2_fossil_reported_kt','bio':'biogenic_kt','method_plain':'method','lcp_names':'linked_plants','Latitude':'lat','Longitude':'lon'})
dump_csv('facilities', F[['row_id','year','country','facility','city','activity','sector','co2_total_kt','co2_fossil_reported_kt','biogenic_kt','method','linked_plants','lat','lon']])
dump('facilities', F[['row_id','year','country','facility','activity','co2_total_kt','biogenic_kt','method']])
# ---- add-ons (2022, 2024)
a1 = lu[lu.reportingYear.isin(SHOWN)].assign(kind='Biomass combustion plant (LCP)', name=lambda d: d.lcpName, city=lambda d: d.lcpCity, basis=lambda d: d.Biomass.round(0).astype(int).astype(str)+' TJ biomass x 110 t/TJ')[['reportingYear','countryName','kind','name','city','sector','bio','basis']]
a2 = wu[wu.reportingYear.isin(SHOWN)].assign(kind='Waste incinerator (indicative)', name=lambda d: d.installationPartName, city=lambda d: d.City_Of_Facility, basis=lambda d: d.totalNominalCapacityAnyWaste.round(1).astype(str)+' t/h x 7000 h x 1 t CO2/t x 52 %')[['reportingYear','countryName','kind','name','city','sector','bio','basis']]
A = pd.concat([a1,a2]).rename(columns={'reportingYear':'year','countryName':'country','bio':'biogenic_kt'}).sort_values(['year','biogenic_kt'], ascending=[True,False])
A = A[A.biogenic_kt>=1]; A['row_id'] = A.year.astype(str)+'-'+(A.groupby('year').cumcount()+1).astype(str)
dump_csv('addons', A[['row_id','year','country','kind','name','city','sector','biogenic_kt','basis']])
dump('addons', A.groupby('year').head(15)[['row_id','year','country','kind','name','biogenic_kt','basis']])   # the 15 largest each year
# ---- assumptions
asm = pd.DataFrame([
 ('Biomass factor for plant fuel data', 110, 100, 112, 't CO2/TJ', 'Median implied factor 107-111 t/TJ at SE, FI, EE, CZ plants that report both totals; IPCC wood default 112'),
 ('Liquor factor, pulp mills (other solid fuels)', 95.3, 95.3, 95.3, 't CO2/TJ', 'IPCC 2006 default for black/sulphite liquor'),
 ('Biogenic share of waste-incineration CO2', 52, 45, 58, '%', 'E-PRTR 5(b) plants reporting a split 2018-24: 52.2 %; EU ETS MWI monitoring 2024: 53 %'),
 ('Sector share: pulp mills 6(a)', 96, 77, 96, '%', 'Weighted share at reporting facilities 2018-24 (low case x 0.8)'),
 ('Sector share: paper & wood products 6(b), outside Nordics', round(100*DON_NN.get('6(b)',np.nan),1), round(80*DON_NN.get('6(b)',np.nan),1), round(100*DON_NN.get('6(b)',np.nan),1), '%', 'Weighted share at reporting facilities outside SE/FI/NO/DK 2018-24'),
 ('Sector share: cement clinker 3(c)(i)', round(100*DON['3(c)(i)'],1), round(80*DON['3(c)(i)'],1), round(100*DON['3(c)(i)'],1), '%', 'Weighted share at reporting facilities 2018-24'),
 ('Sector share: hazardous waste 5(a)', round(100*DON['5(a)'],1), round(80*DON['5(a)'],1), round(100*DON['5(a)'],1), '%', 'Weighted share at reporting facilities 2018-24'),
 ('Incinerator operating hours (no CO2 reported)', 7000, 5000, 7500, 'h/yr', 'Times nominal capacity, 1 t CO2 per t waste; reporting plants show a median near 1.0 t CO2 per t at 7000 h'),
 ('Plant-to-facility link radius', 2, 2, 2, 'km', 'Nearest E-PRTR facility; else same city or name within 50 km'),
], columns=['parameter','central','low','high','unit','basis'])
dump('assumptions', asm)
# ---- benchmarks
wte24 = AL[(AL.year==2024)&(AL.sector=='Waste incineration')].total.sum()/1e3
se24 = cyt[(cyt.countryName=='Sweden')&(cyt.reportingYear==2024)].bio_total.sum()/1e3
bm = pd.DataFrame([
 ('Waste incineration, EEA, 2024', 45.6, round(wte24,1), 'EU ETS monitoring of municipal waste incineration (>20 MW): 85 Mt CO2, 53 % biogenic (Commission data via CEWEP). This estimate: waste incineration as in the sector chart (E-PRTR waste plants, incinerators not reporting CO2, countries carried forward).'),
 ('Sweden, 2024', 47.0, round(se24,1), 'Naturvårdsverket: biogenic CO2 from all biomass combustion in Sweden, including households and transport. This estimate: point sources only.'),
], columns=['benchmark','external_Mt','this_estimate_Mt','note'])
dump('benchmarks', bm)
