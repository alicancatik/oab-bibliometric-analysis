"""Revision 1 analyses (statistical review of manuscript 2076964).
Requires data/analysis_enriched.pkl (analysis.py), raw/ and raw_urgeonly/ (WoS exports),
data/derived/screening_consensus.csv. Writes out/tables/rev_*.csv and data/revision_results.json."""
import re, json, math, glob, importlib.util, sys
from collections import Counter
import numpy as np, pandas as pd
import statsmodels.api as sm
from statsmodels.stats.proportion import proportion_confint
from statsmodels.stats.multitest import multipletests
from scipy.stats import chi2_contingency, norm
import patsy

an = pd.read_pickle("data/analysis_enriched.pkl")
spec = importlib.util.spec_from_file_location("p", "code/parse_wos.py"); p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
OUT = {}
z = norm.ppf(0.975)
lst = lambda v: v if isinstance(v, list) else ([] if v is None or (isinstance(v, float) and math.isnan(v)) else [v])

# ---------------- A. publication-year rule ----------------
raw = pd.DataFrame([p.flatten(r) for f in sorted(glob.glob("raw/*.txt")) for r in p.parse_file(f)]).drop_duplicates("UT")
urge = {" ".join(r["UT"]).strip() for f in glob.glob("raw_urgeonly/*.txt") for r in p.parse_file(f)}
d7 = raw[~raw.UT.isin(urge) & ~raw.DT.str.contains("Retracted")].copy()
d7["PYf"] = d7.PY.astype(int)
d7["EAy"] = d7.EA.fillna("").astype(str).str.extract(r"(\d{4})")[0].astype(float)
d7["Yea"] = d7.EAy.fillna(d7.PYf).astype(int)          # early-access (first online) year rule
ina = d7.UT.isin(set(an.UT))
OUT["year_rule"] = dict(
    analysis_set_with_EA=int(d7[ina].EAy.notna().sum()),
    EA_year_differs=int((ina & d7.EAy.notna() & (d7.EAy != d7.PYf)).sum()),
    EA_le2022_final_ge2023=int((ina & (d7.EAy <= 2022) & (d7.PYf >= 2023)).sum()),
    EA_2025_final_2026=int(((d7.EAy == 2025) & (d7.PYf == 2026)).sum()),
    EA_lt2004_final_2004=int((ina & (d7.EAy < 2004)).sum()))
# sensitivity: early-access-year rule for every year (2026 final-year records with EA 2025 re-enter as 2025)
ea = d7[(d7.Yea >= 2004) & (d7.Yea <= 2025)].copy()
ea["P"] = np.where(ea.Yea <= 2022, "P1", "P2")
def nb_apc(counts):
    X = sm.add_constant(np.arange(len(counts)))
    m = sm.GLM(counts, X, family=sm.families.NegativeBinomial(alpha=0.01)).fit()
    return round((math.exp(m.params[1]) - 1) * 100, 2), [round((math.exp(c) - 1) * 100, 2) for c in m.conf_int()[1]]
ya = ea.groupby("Yea").size().reindex(range(2004, 2026), fill_value=0)
apc, ci = nb_apc(ya.values)
cc = an.set_index("UT").CC
ea["CC"] = ea.UT.map(cc)
sh = lambda d, c: round((d.CC == c).sum() / d.CC.notna().sum() * 100, 1)
OUT["year_rule"]["EA_rule"] = dict(n=len(ea), P1=int((ea.P == "P1").sum()), P2=int((ea.P == "P2").sum()), y2022=int(ya[2022]), y2023=int(ya[2023]), y2025=int(ya[2025]),
    APC=apc, APC_CI=ci, P1_mean=round(ya.loc[:2022].mean(), 1), P2_mean=round(ya.loc[2023:].mean(), 1),
    shares={c: [sh(ea[ea.P == "P1"], c), sh(ea[ea.P == "P2"], c)] for c in ["USA", "China", "Türkiye", "UK", "Japan"]},
    note="CC missing for the 57 records not in analysis set; shares over records with known CC")
pd.DataFrame(dict(final_year=an.groupby("Y").size().reindex(range(2004, 2026)), early_access_rule=ya)).to_csv("out/tables/rev_annual_year_rules.csv")

# ---------------- B. 2023 drop: journals ----------------
j = an[an.Y.isin([2021, 2022, 2023, 2024, 2025])].groupby(["SO", "Y"]).size().unstack(fill_value=0)
j["d"] = j[2023] - j[2022]
drop = j.sort_values("d").head(12)
drop.to_csv("out/tables/rev_journals_2022_2023.csv")
gone = j[(j[2022] > 0) & (j[[2023, 2024, 2025]].sum(axis=1) == 0)]
OUT["drop_2023"] = dict(y2022=int((an.Y == 2022).sum()), y2023=int((an.Y == 2023).sum()),
    top_decreases=[(k, int(r[2022]), int(r[2023])) for k, r in drop.iterrows()][:8],
    journals_absent_after_2022=dict(n=int(len(gone)), records_2022=int(gone[2022].sum()), records_2021=int(gone[2021].sum())))
for jn in ["INTERNATIONAL JOURNAL OF ENVIRONMENTAL RESEARCH AND PUBLIC HEALTH", "JOURNAL OF HEALTHCARE ENGINEERING", "EVIDENCE-BASED COMPLEMENTARY AND ALTERNATIVE MEDICINE",
           "COMPUTATIONAL AND MATHEMATICAL METHODS IN MEDICINE", "BIOMED RESEARCH INTERNATIONAL", "MEDICINE", "FRONTIERS IN PHARMACOLOGY", "JOURNAL OF CLINICAL MEDICINE"]:
    if jn in j.index: OUT["drop_2023"].setdefault("selected", {})[jn] = {int(y): int(j.loc[jn, y]) for y in [2021, 2022, 2023, 2024, 2025]}
# document types and early access in 2022 vs 2023
OUT["drop_2023"]["reviews"] = {int(y): int(((an.Y == y) & an.DT.str.startswith("Review")).sum()) for y in [2021, 2022, 2023, 2024, 2025]}
OUT["drop_2023"]["by_country"] = {c: {int(y): int(((an.Y == y) & (an.CC == c)).sum()) for y in [2021, 2022, 2023, 2024, 2025]} for c in ["USA", "China", "Japan", "UK", "South Korea", "Taiwan", "Türkiye"]}

# ---------------- C. precision ----------------
S = pd.read_csv("data/derived/screening_consensus.csv")
A = S[S.stratum.str.startswith("A")].copy()
A["in_set"] = A.UT.isin(set(an.UT)); A["rel"] = A.final == "relevant"
meta = an.set_index("UT")
Ai = A[A.in_set].copy(); Ai["P"] = Ai.UT.map(meta.P)
def wil(k, n):
    lo, hi = proportion_confint(k, n, method="wilson"); return [round(k / n * 100, 1), round(lo * 100, 1), round(hi * 100, 1)]
OUT["precision"] = dict(sample=len(A), not_in_final=int((~A.in_set).sum()), n=len(Ai), relevant=int(Ai.rel.sum()), est=wil(Ai.rel.sum(), len(Ai)),
    by_period={pp: dict(n=int((Ai.P == pp).sum()), relevant=int(Ai[Ai.P == pp].rel.sum()), est=wil(Ai[Ai.P == pp].rel.sum(), (Ai.P == pp).sum())) for pp in ["P1", "P2"]},
    period_test_p=float(chi2_contingency(pd.crosstab(Ai.P, Ai.rel))[1]) if Ai.P.nunique() == 2 else None)
from scipy.stats import fisher_exact
ct = pd.crosstab(Ai.P, Ai.rel); OUT["precision"]["period_fisher_p"] = float(fisher_exact(ct.values)[1])
# title/author-keyword restriction: which sampled records match a search term in TI or DE
TERMS = r"overactive bladder|overactive urinary bladder|urinary bladder,? overactive|bladder overactivity|bladder hyperactivity|urgency urinary incontinence|urge urinary incontinence"
txt_tk = (meta.TI.fillna("").str.lower() + " | " + meta.DE.apply(lambda v: " ".join(lst(v)).lower()))
Ai["tk"] = Ai.UT.map(txt_tk.str.contains(TERMS))
rel = Ai[Ai.rel]
OUT["precision"]["TI_AK_only"] = dict(records=int(Ai.tk.sum()), relevant=int(Ai[Ai.tk].rel.sum()), precision=wil(Ai[Ai.tk].rel.sum(), Ai.tk.sum()),
    relevant_lost=int((~rel.tk).sum()), relevant_total=len(rel), lost_pct=wil((~rel.tk).sum(), len(rel)))
# NHANES records in the sample
nhx = (meta.TI.fillna("") + " " + meta.AB.fillna("")).str.lower().str.contains("nhanes|national health and nutrition examination")
Ai["nh"] = Ai.UT.map(nhx); OUT["precision"]["nhanes_in_sample"] = dict(n=int(Ai.nh.sum()), relevant=int(Ai[Ai.nh].rel.sum()))
# whole-set NHANES records: does OAB appear in the title?
nh_all = an[an.UT.map(nhx)]
OUT["nhanes_oab_in_title"] = dict(n=len(nh_all), with_term_in_title=int(nh_all.TI.str.lower().str.contains(TERMS + r"|\boab\b").sum()))

# ---------------- D. themes ----------------
TH = [c for c in an.columns if c.startswith("TH_")]
rows = []
def rr_ci(a, n1, b, n2):
    rr = (b / n2) / (a / n1); se = math.sqrt(1 / a - 1 / n1 + 1 / b - 1 / n2)
    return rr, rr * math.exp(-z * se), rr * math.exp(z * se)
for c in TH:
    for lab, ref in [("P1", an.Y <= 2022), ("2020-2022", an.Y.between(2020, 2022))]:
        a, n1 = int(an[ref][c].sum()), int(ref.sum()); b, n2 = int(an[an.Y >= 2023][c].sum()), int((an.Y >= 2023).sum())
        rr, lo, hi = rr_ci(a, n1, b, n2)
        p_unc = chi2_contingency([[a, n1 - a], [b, n2 - b]], correction=False)[1]
        rows.append(dict(theme=c[3:], reference=lab, ref_n=a, ref_total=n1, ref_per1000=round(a / n1 * 1000, 1), P2_n=b, P2_total=n2,
                         P2_per1000=round(b / n2 * 1000, 1), RR=round(rr, 2), RR_lo=round(lo, 2), RR_hi=round(hi, 2), p=p_unc))
TT = pd.DataFrame(rows)
TT["q_BH"] = np.nan
for lab in ["P1", "2020-2022"]:
    m = TT.reference == lab; TT.loc[m, "q_BH"] = multipletests(TT.loc[m, "p"], method="fdr_bh")[1]
TT.to_csv("out/tables/rev_themes_rr.csv", index=False)
OUT["themes_rr"] = TT.round(4).to_dict("records")
# whole-series models: binomial GLM with natural cubic spline (df=4) and segmented (one breakpoint) logit model
yrs = an.groupby("Y")
g = pd.DataFrame({c: yrs[c].sum() for c in TH}); g["N"] = yrs.size(); g["t"] = g.index - 2004
seg_rows, spl = [], {}
for c in TH:
    y = g[c].values.astype(float); n = g.N.values.astype(float)
    endog = np.column_stack([y, n - y])
    Xs = patsy.dmatrix("cr(t, df=4, constraints='center')", g, return_type="dataframe")
    ms = sm.GLM(endog, Xs, family=sm.families.Binomial()).fit()
    pr = ms.get_prediction(Xs).summary_frame()
    spl[c[3:]] = dict(fit=(pr["mean"] * 1000).round(1).tolist(), lo=(pr["mean_ci_lower"] * 1000).round(1).tolist(), hi=(pr["mean_ci_upper"] * 1000).round(1).tolist())
    ml = sm.GLM(endog, sm.add_constant(g.t.values.astype(float)), family=sm.families.Binomial()).fit()
    best = None
    for bp in range(2007, 2023):           # breakpoint year: slope changes after bp (>= 3 years on each side)
        X = np.column_stack([np.ones(len(g)), g.t.values, np.maximum(g.index.values - bp, 0)]).astype(float)
        m = sm.GLM(endog, X, family=sm.families.Binomial()).fit()
        if best is None or m.deviance < best[1].deviance: best = (bp, m)
    bp, m = best
    X = np.column_stack([np.ones(len(g)), g.t.values, np.maximum(g.index.values - bp, 0)]).astype(float)
    mq = sm.GLM(endog, X, family=sm.families.Binomial()).fit()
    phi = max(1.0, mq.pearson_chi2 / mq.df_resid)                         # quasi-binomial: inflate variance if overdispersed
    b1, b2 = mq.params[1], mq.params[2]; V = mq.cov_params() * phi
    se_post = math.sqrt(V[1, 1] + V[2, 2] + 2 * V[1, 2])
    # LR-type F test for the breakpoint vs linear (quasi): (dev_lin - dev_seg)/phi
    F = (ml.deviance - m.deviance) / phi
    from scipy.stats import f as fdist
    seg_rows.append(dict(theme=c[3:], linear_OR_per_year=round(math.exp(ml.params[1]), 3), breakpoint=bp,
        OR_before=round(math.exp(b1), 3), OR_before_lo=round(math.exp(b1 - z * math.sqrt(V[1, 1])), 3), OR_before_hi=round(math.exp(b1 + z * math.sqrt(V[1, 1])), 3),
        OR_after=round(math.exp(b1 + b2), 3), OR_after_lo=round(math.exp(b1 + b2 - z * se_post), 3), OR_after_hi=round(math.exp(b1 + b2 + z * se_post), 3),
        p_slope_change=float(2 * (1 - norm.cdf(abs(b2) / math.sqrt(V[2, 2])))), F_vs_linear=round(F, 2), p_F=float(1 - fdist.cdf(F, 1, mq.df_resid)), dispersion=round(phi, 2)))
SEG = pd.DataFrame(seg_rows); SEG["q_BH_slope_change"] = multipletests(SEG.p_slope_change, method="fdr_bh")[1]
SEG.to_csv("out/tables/rev_themes_segmented.csv", index=False)
OUT["themes_segmented"] = SEG.round(4).to_dict("records"); OUT["themes_spline"] = spl

# ---------------- E. countries ----------------
cnt = an.groupby(["CC", "P"]).size().unstack(fill_value=0)
N1, N2 = int(cnt.P1.sum()), int(cnt.P2.sum())
cnt["r1"] = cnt.P1.rank(ascending=False, method="min").astype(int); cnt["r2"] = cnt.P2.rank(ascending=False, method="min").astype(int)
sel = sorted(set(cnt.sort_values("P1", ascending=False).head(10).index) | set(cnt.sort_values("P2", ascending=False).head(10).index), key=lambda c: -cnt.loc[c, "P1"])
crow = []
for c in sel:
    a, b = int(cnt.loc[c, "P1"]), int(cnt.loc[c, "P2"]); p1, p2 = a / N1, b / N2
    d = p2 - p1
    # Newcombe hybrid score CI for difference of independent proportions
    l1, u1 = proportion_confint(a, N1, method="wilson"); l2, u2 = proportion_confint(b, N2, method="wilson")
    lo = d - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2); hi = d + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)
    tab = [[a, N1 - a], [b, N2 - b]]
    crow.append(dict(country=c, P1=a, P1_pct=round(p1 * 100, 1), rank1=int(cnt.loc[c, "r1"]), P2=b, P2_pct=round(p2 * 100, 1), rank2=int(cnt.loc[c, "r2"]),
                     diff_pp=round(d * 100, 1), lo=round(lo * 100, 1), hi=round(hi * 100, 1),
                     p_uncorrected=chi2_contingency(tab, correction=False)[1], p_yates=chi2_contingency(tab, correction=True)[1]))
CT = pd.DataFrame(crow)
CT["q_uncorrected"] = multipletests(CT.p_uncorrected, method="fdr_bh")[1]; CT["q_yates"] = multipletests(CT.p_yates, method="fdr_bh")[1]
CT.to_csv("out/tables/rev_countries.csv", index=False)
OUT["countries"] = dict(denominators=dict(P1=N1, P2=N2, P1_unknown=int((an.P == "P1").sum() - N1), P2_unknown=int((an.P == "P2").sum() - N2)),
                        table=CT.round(4).to_dict("records"))
# corresponding-author handling
rp = an.RP.fillna("")
OUT["countries"]["rp"] = dict(no_RP=int((rp == "").sum()), multiple_RP=int(rp.str.count(r"\(corresponding author\)").gt(1).sum()),
    multiple_RP_diff_country=None)
def rp_countries(s):
    segs = re.split(r"\(corresponding author\),?", s)[1:]
    out = set()
    for sg in segs:
        a = sg.split(";")[0].strip().rstrip(".")
        if a:
            last = a.split(",")[-1].strip().upper()
            out.add("USA" if last.endswith(" USA") or last == "USA" else last)
    return out
mc = rp.apply(rp_countries)
OUT["countries"]["rp"]["multiple_RP_diff_country"] = int((mc.apply(len) > 1).sum())

# ---------------- F. citations ----------------
tc = an.TC
OUT["citations"] = dict(total_received=int(tc.sum()), median=float(tc.median()), q1=float(tc.quantile(.25)), q3=float(tc.quantile(.75)),
    zero=int((tc == 0).sum()),
    by_period={pp: dict(median=float(an[an.P == pp].TC.median()), q1=float(an[an.P == pp].TC.quantile(.25)), q3=float(an[an.P == pp].TC.quantile(.75))) for pp in ["P1", "P2"]})
ncr = an.CR.apply(lambda v: len(lst(v)))
OUT["references"] = dict(records_with_CR=int((ncr > 0).sum()), records_without_CR=int((ncr == 0).sum()), total_refs=int(ncr.sum()),
    without_CR_doctypes=an[ncr == 0].DT.value_counts().to_dict(), without_CR_NR=an[ncr == 0].get("NR", pd.Series(dtype=str)).value_counts().head(5).to_dict())

# ---------------- G. Table 2 frequencies ----------------
K = pd.read_csv("out/tables/keywords_tested_fdr.csv")
OUT["keywords_tested"] = dict(n=len(K), sig=int(((K.ratio >= 2) & (K.q_BH < 0.05)).sum()))
dec = K.copy()
OUT["declining_selected"] = pd.read_csv("out/tables/keywords_all.csv").set_index("kw").loc[
    [k for k in ["tolterodine", "nerve growth factor", "detrusor overactivity", "fesoterodine", "darifenacin", "bladder outlet obstruction"]
     if k in set(pd.read_csv("out/tables/keywords_all.csv").kw)]].reset_index().to_dict("records")

# ---------------- software versions ----------------
import platform, scipy, statsmodels, networkx, igraph, leidenalg, matplotlib
OUT["versions"] = dict(python=platform.python_version(), pandas=pd.__version__, numpy=np.__version__, scipy=scipy.__version__,
                       statsmodels=statsmodels.__version__, networkx=networkx.__version__, igraph=igraph.__version__,
                       leidenalg=leidenalg.version, matplotlib=matplotlib.__version__)
json.dump(OUT, open("data/revision_results.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps(OUT, indent=1, ensure_ascii=False, default=str)[:12000])
