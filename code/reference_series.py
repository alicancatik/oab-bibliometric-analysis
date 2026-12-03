"""OAB output relative to a reference series: WoS category Urology & Nephrology
(English articles and reviews, SCI-EXPANDED + SSCI, final publication year; retrieved 3 Dec 2026 via Analyze Results).
Input: data/derived/reference_urology_nephrology.json, data/analysis_enriched.pkl
Output: out/tables/rev_reference_annual.csv, out/tables/rev_reference_countries.csv"""
import json, math, numpy as np, pandas as pd, statsmodels.api as sm
ref = json.load(open("data/derived/reference_urology_nephrology.json"))
Y = list(range(2004, 2026)); U = np.array([ref["annual_final_year"][str(y)] for y in Y], float)
an = pd.read_pickle("data/analysis_enriched.pkl"); O = an.groupby("Y").size().reindex(Y).values.astype(float)
X = sm.add_constant(np.arange(22.))
def apc(y, off=None):
    m = sm.GLM(y, X, family=sm.families.NegativeBinomial(alpha=0.01), offset=off).fit()
    return round((math.exp(m.params[1]) - 1) * 100, 2), [round((math.exp(c) - 1) * 100, 2) for c in m.conf_int()[1]]
print("Urology & Nephrology APC", apc(U)); print("OAB APC", apc(O)); print("OAB relative to reference (offset)", apc(O, np.log(U)))
pd.DataFrame(dict(year=Y, OAB=O.astype(int), urology_nephrology=U.astype(int), OAB_per1000=(O / U * 1000).round(2))).to_csv("out/tables/rev_reference_annual.csv", index=False)
den = {"P1": ref["P1_total"] - ref["P1_no_country"], "P2": ref["P2_total"] - ref["P2_no_country"]}
rows = []
for p in ["P1", "P2"]:
    sub = an[an.P == p]; n = sub.CALL.apply(len).gt(0).sum(); rc = ref["countries_all_authors"][p]
    for c in ["USA", "China", "Japan", "UK", "South Korea", "Taiwan", "Türkiye", "Italy", "Netherlands", "Canada", "France"]:
        o = sub.CALL.apply(lambda s: c in s).sum()
        r = sum(rc[k] for k in ["England", "Scotland", "Wales", "North Ireland"]) if c == "UK" else rc[c]
        rows.append(dict(P=p, country=c, oab_n=int(o), oab_pct=o / n * 100, ref_n=r, ref_pct=r / den[p] * 100))
D = pd.DataFrame(rows); D["relative"] = D.oab_pct / D.ref_pct; D.to_csv("out/tables/rev_reference_countries.csv", index=False)
print(D.round(2).to_string())
