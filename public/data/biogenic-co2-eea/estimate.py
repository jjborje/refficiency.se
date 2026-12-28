"""Biogenic CO2 from point sources in the EEA (EU27 + IS, LI, NO) from the EEA Industrial Reporting database v16.
Usage: python3 -I estimate.py <uploads_dir> <out_dir>
Units: kt CO2 unless stated (E-PRTR releases are kg; LCP energy input is TJ)."""
import sys, re, glob, unicodedata, numpy as np, pandas as pd
UP, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'
def find(pat):
    hits = sorted(glob.glob(UP+'*'+pat))
    if not hits: sys.exit(f'missing input file *{pat} in {UP}')
    return hits[0]
EEA = ['Austria','Belgium','Bulgaria','Croatia','Cyprus','Czechia','Denmark','Estonia','Finland','France','Germany','Greece',
       'Hungary','Iceland','Ireland','Italy','Latvia','Lithuania','Luxembourg','Malta','Netherlands','Norway','Poland','Portugal',
       'Romania','Slovakia','Slovenia','Spain','Sweden','Liechtenstein']
NORDIC = ['Sweden','Finland','Norway','Denmark']
YEARS = list(range(2017, 2025))
EF_FOS = {'Coal':0.0946,'Lignite':0.101,'Peat':0.106,'LiquidFuels':0.0774,'NaturalGas':0.0561,'OtherGases':0.055}  # kt/TJ
EF_LIQUOR = 0.0953   # kt/TJ, black/sulphite liquor (IPCC 2006 default), applied to 'OtherSolidFuels' at pulp mills (6(a))
CENTRAL = dict(EF_BIO=0.110, S_WTE=0.52, WI_HOURS=7000, DONOR_SCALE=1.0)
LOW     = dict(EF_BIO=0.100, S_WTE=0.45, WI_HOURS=5000, DONOR_SCALE=0.8)
HIGH    = dict(EF_BIO=0.112, S_WTE=0.58, WI_HOURS=7500, DONOR_SCALE=1.0)
STOP = set('''power plant station centrale central centrala kraftwerk heizkraftwerk kraftwarmeverk kraftvarmeverk varmeverk elektrownia
elektrocieplownia cieplownia energie energia energy energi bioenergie bioenergy biomasse biomasa biomassa biomass boiler kessel caldeira
chaudiere caldaia termica termoelectrica thermal heating district unit gmbh spa srl ltd limited oyj kft zrt sarl inst installation part
group groupe societe company werk werke fabrik usine stabilimento impianto planta fabrica combustion steam turbine generation production
produktion heat warme plants centrales lcp installationpart turbina units thermique cogeneration cogeneracion cogenerazione kogeneracja
holding services service industrie industries industrial nord sud ost west'''.split())
def toks(*s):
    out = set()
    for x in s:
        if not isinstance(x, str): continue
        x = unicodedata.normalize('NFKD', x).encode('ascii','ignore').decode().lower()
        out |= {t for t in re.split(r'[^a-z0-9]+', x) if len(t) >= 4 and not t.isdigit() and t not in STOP}
    return out
def norm_city(x):
    if not isinstance(x, str): return None
    return unicodedata.normalize('NFKD', x).encode('ascii','ignore').decode().lower().strip()
def hav(lat1, lon1, lat2, lon2):
    p = np.pi/180; a = np.sin((lat2-lat1)*p/2)**2+np.cos(lat1*p)*np.cos(lat2*p)*np.sin((lon2-lon1)*p/2)**2
    return 2*6371*np.arcsin(np.sqrt(a))

# ---------------- load ----------------
cols = ['countryName','reportingYear','EPRTR_SectorName','EPRTRAnnexIMainActivity','FacilityInspireId','facilityName','city','Longitude','Latitude','Pollutant','Releases']
f14 = pd.read_csv(find('F1_4_Air_Releases_Facilities.csv'), usecols=cols, low_memory=False)
f14 = f14[f14.Pollutant.str.startswith('Carbon dioxide', na=False) & f14.countryName.isin(EEA) & f14.reportingYear.isin(YEARS)]
f14['k'] = np.where(f14.Pollutant.str.contains('excluding biomass'), 'excl', 'tot')
attr = f14.drop_duplicates(['FacilityInspireId','reportingYear'])[cols[:-2]]
FAC0 = attr.merge((f14.pivot_table(index=['FacilityInspireId','reportingYear'], columns='k', values='Releases', aggfunc='sum')/1e6).reset_index(),
                  on=['FacilityInspireId','reportingYear'])
# each facility-year: median and count of the facility's totals in the other years (for outlier screening)
_t = FAC0[['FacilityInspireId','reportingYear','tot']].dropna()
_oth = []
for fid, g in _t.groupby('FacilityInspireId'):
    v = g.set_index('reportingYear').tot
    for yr in v.index:
        o = v.drop(yr); nb = v.reindex([yr-1, yr+1]).dropna()
        _oth.append((fid, yr, o.median() if len(o) else np.nan, len(o), nb.max() if len(nb) else np.nan))
FAC0 = FAC0.merge(pd.DataFrame(_oth, columns=['FacilityInspireId','reportingYear','med_other','n_other','nb_max']), on=['FacilityInspireId','reportingYear'], how='left')
FAC0['n_other'] = FAC0.n_other.fillna(0)
f52 = pd.read_csv(find('F5_2_LCP_Energy_Emissions.csv'), low_memory=False)
f52 = f52[(f52.featureType!='CONFIDENTIAL') & f52.countryName.isin(EEA) & f52.reportingYear.isin(YEARS)]
f52['ft'] = np.where((f52.featureType=='LCPCharacteristics')&(f52.unit=='hours'),'hours', np.where(f52.featureType=='LCPCharacteristics','MW', f52.featureType))
key = ['countryName','reportingYear','LCPInspireId']
la = f52.groupby(key).agg(lcpName=('installationPartName','first'), lcpCity=('City_Of_Facility','first'), lon=('Longitude','first'), lat=('Latitude','first')).reset_index()
LCP0 = la.merge(f52.pivot_table(index=key, columns='ft', values='featureValue', aggfunc='sum').reset_index(), on=key)
for c in ['Biomass','Coal','Lignite','LiquidFuels','NaturalGas','OtherGases','OtherSolidFuels','Peat']: LCP0[c] = LCP0[c].fillna(0)
LCP0['fos_lcp'] = sum(LCP0[k]*v for k,v in EF_FOS.items())
wi = pd.read_csv(find('F7_1_IED_WI_coWI.csv'), low_memory=False)
WI52A = wi[wi.countryName.isin(EEA) & wi.reportingYear.isin(YEARS) & wi.IEDAnnexIMainActivity.astype(str).str.startswith('5.2(a)')].drop_duplicates(['InstallationPartInspireId','reportingYear'])

# ---------------- link LCPs to CO2-reporting facilities ----------------
FAC0['ftok'] = [toks(a,b) for a,b in zip(FAC0.facilityName, FAC0.city)]; FAC0['fcity'] = FAC0.city.map(norm_city)
LCP0['ltok'] = [toks(a,b) for a,b in zip(LCP0.lcpName, LCP0.lcpCity)]; LCP0['lcity'] = LCP0.lcpCity.map(norm_city)
out = []
for (c,y), L in LCP0.groupby(['countryName','reportingYear']):
    L = L.copy(); F = FAC0[(FAC0.countryName==c)&(FAC0.reportingYear==y)&FAC0.Latitude.notna()].reset_index(drop=True)
    L['FacilityInspireId'], L['dist_km'], L['link'] = None, np.inf, 'none'
    if not F.empty:
        D = hav(L.lat.values[:,None], L.lon.values[:,None], F.Latitude.values[None,:], F.Longitude.values[None,:]); D = np.where(np.isnan(D), np.inf, D)
        j = D.argmin(axis=1); dmin = D[np.arange(len(L)), j]
        fid, dist, link = [], [], []
        for i,(lt, lc) in enumerate(zip(L.ltok, L.lcity)):
            if dmin[i] <= 2.0: fid.append(F.FacilityInspireId[j[i]]); dist.append(dmin[i]); link.append('<=2 km'); continue
            cand = np.where(D[i] <= 50)[0]; best, bscore = None, 0
            for k in cand:
                s = len(lt & F.ftok[k]) + (2 if (lc and lc == F.fcity[k]) else 0)
                if s > bscore or (s == bscore and s > 0 and D[i,k] < D[i,best]): best, bscore = k, s
            if best is not None and bscore >= 1: fid.append(F.FacilityInspireId[best]); dist.append(D[i,best]); link.append('name/city <=50 km')
            else: fid.append(None); dist.append(dmin[i]); link.append('none')
        L['FacilityInspireId'], L['dist_km'], L['link'] = fid, dist, link
    out.append(L)
LCP0 = pd.concat(out)

# ---------------- reporting conventions, donors ----------------
def run(p, verbose=False):
    fac, lcp = FAC0.copy(), LCP0.copy()
    lcp['bio_lcp'] = lcp.Biomass*p['EF_BIO']
    agg = lcp[lcp.link!='none'].groupby(['FacilityInspireId','reportingYear']).agg(nLCP=('LCPInspireId','nunique'), bioTJ=('Biomass','sum'),
          bio_lcp=('bio_lcp','sum'), fos_lcp=('fos_lcp','sum'), osfTJ=('OtherSolidFuels','sum'),
          lcp_names=('lcpName', lambda s: '; '.join(sorted(set(map(str,s)))[:4]))).reset_index()
    fac = fac.merge(agg, on=['FacilityInspireId','reportingYear'], how='left'); fac['has_lcp'] = fac.nLCP.notna()
    for c in ['bioTJ','bio_lcp','fos_lcp','osfTJ']: fac[c] = fac[c].fillna(0)
    wte = set(zip(WI52A.Parent_FacilityInspireId, WI52A.reportingYear))
    fac['is_wte'] = fac.EPRTRAnnexIMainActivity.eq('5(b)') | pd.Series([(f,y) in wte for f,y in zip(fac.FacilityInspireId, fac.reportingYear)], index=fac.index)
    # outlier screening: a total >5x both the facility's median in other years and its neighbouring years (and >300 kt), unsupported by plant fuel data,
    # or a waste facility above 2.5 Mt, is treated as a reporting error and replaced by the facility's median of other years
    fac['tot_reported'], fac['excl_reported'] = fac.tot, fac.excl
    spike = (fac.n_other>=2) & (fac.tot > 5*fac.med_other) & (fac.tot > 300) & (fac.nb_max.isna() | (fac.tot > 5*fac.nb_max)) & ~(fac.has_lcp & ((fac.fos_lcp+fac.bio_lcp) >= 0.5*fac.tot))
    wcap = fac.EPRTRAnnexIMainActivity.astype(str).str.startswith('5(') & (fac.tot > 2500)
    fac['outlier'] = spike | wcap
    rep_ok = fac.outlier & (fac.n_other>=1)
    fac.loc[rep_ok, 'tot'] = fac.loc[rep_ok, 'med_other']
    fac.loc[rep_ok & (fac.excl > fac.tot), 'excl'] = fac.loc[rep_ok & (fac.excl > fac.tot), 'tot']
    fac.loc[fac.outlier & ~rep_ok, ['tot','excl']] = np.nan
    fac['pair'] = fac.tot.notna() & fac.excl.notna(); fac['bio_pair'] = fac.tot - fac.excl
    fac['pair_ok'] = fac.pair & (fac.excl <= fac.tot*1.005)
    incons = fac.pair_ok & fac.has_lcp & (fac.bio_lcp > 2*fac.bio_pair.clip(lower=0)+100) & (fac.excl > 2*fac.fos_lcp+100)
    fac.loc[incons,'pair_ok'] = False; fac['pair_flag'] = incons | (fac.pair & (fac.excl > fac.tot*1.005))
    P = fac[fac.pair_ok & (fac.tot>0)]
    own = P.assign(share=(P.bio_pair.clip(lower=0)/P.tot).clip(upper=1))[['FacilityInspireId','reportingYear','share']]
    own_d = {k: g[['reportingYear','share']].values for k,g in own.groupby('FacilityInspireId')}
    def donors(q):
        g = q.groupby('EPRTRAnnexIMainActivity').apply(lambda g: pd.Series({'nfac':g.FacilityInspireId.nunique(), 'share':g.bio_pair.clip(lower=0).sum()/g.tot.sum()}))
        return {a: r.share for a,r in g.iterrows() if r.nfac>=5 and r.share>=0.02 and (a.startswith('3') or a.startswith('5(a)') or a.startswith('6') or a.startswith('8'))}
    DON = donors(P[P.reportingYear>=2018]); DON_NN = donors(P[(P.reportingYear>=2018)&~P.countryName.isin(NORDIC)])
    cy = fac.groupby(['countryName','reportingYear']).agg(n=('tot','size'), npair=('pair','sum')).reset_index()
    cy['systematic'] = cy.npair/cy.n >= 0.8
    fac = fac.merge(cy[['countryName','reportingYear','systematic']], on=['countryName','reportingYear'])
    def own_share(fid, yr):
        a = own_d.get(fid)
        if a is None: return np.nan
        a = a[a[:,0]!=yr]
        if len(a)==0: return np.nan
        return a[np.argsort(np.abs(a[:,0]-yr)+0.1*(a[:,0]>yr))[0],1]
    def est(r):
        act, tot = r.EPRTRAnnexIMainActivity, r.tot
        if act == '5(d)': return 0.0, 'excluded: landfill (diffuse)'
        if r.pair_ok: return max(tot-r.excl, 0.0), 'reported split'
        if pd.isna(tot):
            return (r.bio_lcp, 'LCP fuel (no total reported)') if r.bio_lcp>0 else (0.0, 'unresolved: only fossil CO2 reported')
        if r.systematic and not r.pair: return max(tot-r.fos_lcp, 0.0), 'systematic reporter, split missing => biogenic'
        lc = None
        if r.has_lcp:
            bio_l = r.bio_lcp + (r.osfTJ*EF_LIQUOR if act=='6(a)' else 0.0)
            if bio_l > 0:
                if tot > r.fos_lcp + 0.3*bio_l: lc, how, incl = min(bio_l, max(tot-r.fos_lcp, 0.0)), 'LCP fuel data (capped at reported total)', True
                else: lc, how, incl = bio_l, 'LCP fuel data (reported total looks fossil-only)', False
            else: lc, how, incl = 0.0, 'LCP fuel data: no biomass', True
            if r.is_wte and incl:
                lc += p['S_WTE']*max(tot - r.fos_lcp - lc, 0.0); how += ' + waste share of residual'
            explains = (r.fos_lcp + lc) >= 0.7*tot
        sh, src = np.nan, None
        if act == '5(b)':
            s = own_share(r.FacilityInspireId, r.reportingYear)
            sh, src = (s, 'own split from another year') if pd.notna(s) else (p['S_WTE'], 'waste default share')
        elif act == '1(c)':
            if r.is_wte and not r.has_lcp: sh, src = p['S_WTE']*0.5, 'CHP with waste line: half waste share'
            elif not r.has_lcp:
                s = own_share(r.FacilityInspireId, r.reportingYear)
                if pd.notna(s): sh, src = s, 'own split from another year'
        else:
            s = own_share(r.FacilityInspireId, r.reportingYear)
            if pd.notna(s): sh, src = s, 'own split from another year'
            else:
                d = DON_NN.get(act) if (act=='6(b)' and r.countryName not in NORDIC) else DON.get(act)
                if d is not None: sh, src = min(d*p['DONOR_SCALE'],1.0), 'activity donor share'
                elif r.is_wte and not r.has_lcp: sh, src = p['S_WTE']*0.5, 'site with waste line: half waste share'
        alt = sh*tot if pd.notna(sh) else None
        if lc is not None:
            if explains or alt is None: return lc, how
            return (lc, how) if lc >= alt else (alt, src)
        if alt is not None: return alt, src
        return 0.0, 'assumed fossil (no biomass evidence)'
    rr = fac.apply(est, axis=1, result_type='expand'); fac['bio'], fac['method'] = rr[0], rr[1]
    fac.loc[fac.outlier, 'method'] = np.where(fac.loc[fac.outlier, 'tot'].isna(), 'excluded: implausible reported total', fac.loc[fac.outlier, 'method'] + ' [reported total replaced: outlier]')
    # add-ons
    lu = lcp[(lcp.link=='none') & (lcp.Biomass>0)].copy(); lu['bio'] = lu.bio_lcp
    co2f = set(zip(fac.FacilityInspireId, fac.reportingYear))
    wu = WI52A[[ (f,y) not in co2f for f,y in zip(WI52A.Parent_FacilityInspireId, WI52A.reportingYear)]].copy()
    wu['co2_tot'] = wu.totalNominalCapacityAnyWaste.fillna(0)*p['WI_HOURS']/1e3; wu['bio'] = wu.co2_tot*p['S_WTE']
    rep = fac.groupby(['countryName','reportingYear']).agg(co2_tot=('tot','sum'), bio_fac=('bio','sum'), nfac=('FacilityInspireId','nunique')).reset_index()
    cyt = rep.merge(lu.groupby(['countryName','reportingYear']).bio.sum().rename('bio_lcp_unlinked').reset_index(), how='left', on=['countryName','reportingYear'])\
             .merge(wu.groupby(['countryName','reportingYear']).bio.sum().rename('bio_wi_unlinked').reset_index(), how='left', on=['countryName','reportingYear']).fillna({'bio_lcp_unlinked':0,'bio_wi_unlinked':0})
    rows = []
    for c in EEA:
        for y in YEARS:
            hit = cyt[(cyt.countryName==c)&(cyt.reportingYear==y)]
            if len(hit): rows.append({**hit.iloc[0].to_dict(), 'source_year':y}); continue
            prev = cyt[(cyt.countryName==c)&(cyt.reportingYear<y)]
            if len(prev): r = prev.sort_values('reportingYear').iloc[-1].to_dict(); sy = r['reportingYear']; r.update(reportingYear=y, source_year=sy); rows.append(r)
    cyt = pd.DataFrame(rows)
    cyt['bio_core'] = cyt.bio_fac + cyt.bio_lcp_unlinked; cyt['bio_total'] = cyt.bio_core + cyt.bio_wi_unlinked
    return fac, lu, wu, cyt, DON, DON_NN

res = {}
for name, p in [('central',CENTRAL),('low',LOW),('high',HIGH)]:
    res[name] = run(p)
    t = res[name][3].groupby('reportingYear')[['bio_fac','bio_lcp_unlinked','bio_wi_unlinked','bio_core','bio_total']].sum()/1e3
    print(name, '\n', t.round(1).to_string())
fac, lu, wu, cyt, DON, DON_NN = res['central']
print('donors:', {k:round(v,3) for k,v in DON.items()}, '| non-Nordic:', {k:round(v,3) for k,v in DON_NN.items()})
print('LCP link types (biomass LCPs, 2022):', LCP0[(LCP0.reportingYear==2022)&(LCP0.Biomass>0)].groupby('link').Biomass.agg(['size','sum']).to_dict())
pd.to_pickle(res, OUT+'results.pkl'); LCP0.to_pickle(OUT+'lcp_linked.pkl')

# ---------------- CSV outputs ----------------
cols_out = ['reportingYear','countryName','FacilityInspireId','facilityName','city','Latitude','Longitude','EPRTRAnnexIMainActivity','EPRTR_SectorName',
            'tot_reported','excl_reported','tot','excl','bio','method','is_wte','has_lcp','lcp_names','bioTJ','bio_lcp','fos_lcp','osfTJ','outlier']
fac[cols_out].rename(columns={'tot':'co2_total_used_kt','excl':'co2_excl_biomass_used_kt','tot_reported':'co2_total_reported_kt','excl_reported':'co2_excl_biomass_reported_kt',
     'bio':'biogenic_kt','bioTJ':'lcp_biomass_TJ','bio_lcp':'lcp_biogenic_kt','fos_lcp':'lcp_fossil_kt','osfTJ':'lcp_other_solid_fuels_TJ'}).to_csv(OUT+'facility_estimates.csv', index=False)
lu[['reportingYear','countryName','LCPInspireId','lcpName','lcpCity','lat','lon','Biomass','bio','dist_km']].rename(columns={'Biomass':'biomass_TJ','bio':'biogenic_kt'}).to_csv(OUT+'unlinked_biomass_lcps.csv', index=False)
wu[['reportingYear','countryName','InstallationPartInspireId','installationPartName','City_Of_Facility','totalNominalCapacityAnyWaste','co2_tot','bio']].rename(columns={'co2_tot':'co2_total_kt_indicative','bio':'biogenic_kt_indicative'}).to_csv(OUT+'unlinked_incinerators.csv', index=False)
cyt.to_csv(OUT+'country_year.csv', index=False)
lo_t, hi_t = res['low'][3].groupby('reportingYear').bio_total.sum(), res['high'][3].groupby('reportingYear').bio_total.sum()
yt = cyt.groupby('reportingYear')[['co2_tot','bio_fac','bio_lcp_unlinked','bio_wi_unlinked','bio_core','bio_total']].sum().assign(bio_total_low=lo_t, bio_total_high=hi_t)
yt.to_csv(OUT+'eea_by_year.csv'); print('CSV outputs written to', OUT)
