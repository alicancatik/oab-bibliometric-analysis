"""Descriptive + period-comparison analyses for the OAB bibliometric study.
Input: data/analysis.pkl (7,952 records). Output: out/tables/*.csv, out/fig/*.png, data/results.json
"""
import re, json, math
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2_contingency, fisher_exact
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

Path("out/tables").mkdir(parents=True, exist_ok=True); Path("out/fig").mkdir(parents=True, exist_ok=True)
an = pd.read_pickle("data/analysis.pkl").copy()
an["Y"] = an.PY.astype(int); an["P"] = np.where(an.Y <= 2022, "P1", "P2")
an["TC"] = pd.to_numeric(an.TC, errors="coerce").fillna(0).astype(int)
lst = lambda v: v if isinstance(v, list) else ([] if v is None or (isinstance(v,float) and math.isnan(v)) else [v])
R = {}

# ---------- 1. annual output ----------
yr = an.groupby("Y").size().reindex(range(2004, 2026), fill_value=0)
yr.to_csv("out/tables/annual.csv", header=["n"])
X = sm.add_constant(np.arange(len(yr)))
nb = sm.GLM(yr.values, X, family=sm.families.NegativeBinomial(alpha=0.01)).fit()
pois = sm.GLM(yr.values, X, family=sm.families.Poisson()).fit()
disp = pois.pearson_chi2 / pois.df_resid
mdl = nb if disp > 1.5 else pois
apc = (math.exp(mdl.params[1]) - 1) * 100
ci = [(math.exp(x) - 1) * 100 for x in mdl.conf_int()[1]]
cagr = lambda a, b, n: ((b / a) ** (1 / n) - 1) * 100
R["annual"] = dict(total=int(yr.sum()), y2004=int(yr[2004]), y2025=int(yr[2025]), peak_year=int(yr.idxmax()), peak=int(yr.max()),
    P1_n=int(yr.loc[:2022].sum()), P2_n=int(yr.loc[2023:].sum()),
    P1_mean=round(yr.loc[:2022].mean(), 1), P2_mean=round(yr.loc[2023:].mean(), 1),
    CAGR_2004_2025=round(cagr(yr[2004], yr[2025], 21), 2), CAGR_P1=round(cagr(yr[2004], yr[2022], 18), 2),
    CAGR_P2=round(cagr(yr[2022], yr[2025], 3), 2),
    model="negative binomial" if mdl is nb else "Poisson", dispersion=round(disp, 2),
    APC=round(apc, 2), APC_CI=[round(c, 2) for c in ci], p=float(mdl.pvalues[1]),
    reviews_P1=int(((an.P == "P1") & an.DT.str.startswith("Review")).sum()),
    reviews_P2=int(((an.P == "P2") & an.DT.str.startswith("Review")).sum()))
# did output fall after 2019? (Wang et al. claim)
R["annual"]["y2019_2022"] = {int(k): int(v) for k, v in yr.loc[2018:2025].items()}

# ---------- 2. countries ----------
FIX = {"PEOPLES R CHINA": "China", "ENGLAND": "UK", "SCOTLAND": "UK", "WALES": "UK", "NORTH IRELAND": "UK",
       "U ARAB EMIRATES": "UAE", "TURKIYE": "Türkiye", "TURKEY": "Türkiye", "SOUTH KOREA": "South Korea",
       "REPUBLIC OF KOREA": "South Korea", "KOREA": "South Korea", "TAIWAN": "Taiwan", "USA": "USA"}
def ctry(addr):
    a = addr.strip().rstrip(".")
    a = re.sub(r"^\[[^\]]*\]\s*", "", a)
    last = a.split(",")[-1].strip().upper()
    if last.endswith(" USA") or last == "USA": return "USA"
    return FIX.get(last, last.title())
def rp_country(rp):
    if not isinstance(rp, str) or not rp: return None
    first = rp.split(";")[0] if "(corresponding author)" in rp else rp
    seg = re.split(r"\(corresponding author\),?", rp)
    tail = seg[1] if len(seg) > 1 else rp
    return ctry(tail.split(";")[0])
an["CC"] = an.RP.apply(rp_country)
def all_c(c1):
    s = set()
    for a in lst(c1): s.add(ctry(a))
    return s
an["CALL"] = an.C1.apply(all_c)
an.loc[an.CC.isna(), "CC"] = an.loc[an.CC.isna(), "CALL"].apply(lambda s: sorted(s)[0] if s else None)
an["MCP"] = an.CALL.apply(lambda s: len(s) > 1)
cnt = an.groupby(["CC", "P"]).size().unstack(fill_value=0)
for p in ["P1", "P2"]: cnt[p + "_%"] = (cnt[p] / cnt[p].sum() * 100).round(2)
cnt["Total"] = cnt.P1 + cnt.P2
cnt["Rank_P1"] = cnt.P1.rank(ascending=False, method="min").astype(int)
cnt["Rank_P2"] = cnt.P2.rank(ascending=False, method="min").astype(int)
cnt["Delta_pp"] = (cnt["P2_%"] - cnt["P1_%"]).round(2)
mcp = an.groupby("CC").MCP.mean().mul(100).round(1)
cnt["MCP_%"] = mcp
cites = an.groupby("CC").TC.sum(); cnt["TC"] = cites
cnt = cnt.sort_values("Total", ascending=False)
cnt.to_csv("out/tables/countries.csv")
R["countries_top15"] = cnt.head(15)[["P1", "P1_%", "Rank_P1", "P2", "P2_%", "Rank_P2", "Delta_pp", "MCP_%", "TC"]].reset_index().to_dict("records")
R["n_countries"] = int((cnt.Total > 0).sum()); R["unknown_country"] = int(an.CC.isna().sum())
R["MCP_rate"] = {p: round(an[an.P == p].MCP.mean() * 100, 1) for p in ["P1", "P2"]}
t = pd.crosstab(an.P, an.MCP); R["MCP_p"] = float(chi2_contingency(t)[1])
# country share chi-square for movers (top 10 of either period)
movers = []
for c in set(cnt.sort_values("P1", ascending=False).head(10).index) | set(cnt.sort_values("P2", ascending=False).head(10).index):
    a, b = cnt.loc[c, "P1"], cnt.loc[c, "P2"]
    p = chi2_contingency([[a, cnt.P1.sum() - a], [b, cnt.P2.sum() - b]])[1]
    movers.append(dict(country=c, P1_pct=cnt.loc[c, "P1_%"], P2_pct=cnt.loc[c, "P2_%"], delta=cnt.loc[c, "Delta_pp"], p=p))
pd.DataFrame(movers).sort_values("delta").to_csv("out/tables/country_movers.csv", index=False)

# ---------- 3. journals ----------
j = an.groupby(["SO", "P"]).size().unstack(fill_value=0); j["Total"] = j.sum(axis=1)
j = j.sort_values("Total", ascending=False); j["%"] = (j.Total / len(an) * 100).round(2)
j["TC"] = an.groupby("SO").TC.sum()
j.to_csv("out/tables/journals.csv")
R["journals_top10"] = j.head(10).reset_index().to_dict("records")
R["n_journals"] = int(len(j))
R["journals_top10_P2"] = j.sort_values("P2", ascending=False).head(10)[["P2"]].reset_index().to_dict("records")

# ---------- 4. citations ----------
top = an.sort_values("TC", ascending=False).head(10)
first_au = lambda v: lst(v)[0] if lst(v) else ""
top10 = pd.DataFrame(dict(TI=top.TI, AU=top.AU.apply(first_au), SO=top.SO, PY=top.Y, TC=top.TC, DT=top.DT, UT=top.UT, DI=top.get("DI")))
top10.to_csv("out/tables/top10_cited.csv", index=False); R["top10_cited"] = top10.to_dict("records")
an["age"] = 2026 - an.Y
an["TCpy"] = an.TC / an.age
p2top = an[an.P == "P2"].sort_values("TC", ascending=False).head(10)
pd.DataFrame(dict(TI=p2top.TI, AU=p2top.AU.apply(first_au), SO=p2top.SO, PY=p2top.Y, TC=p2top.TC)).to_csv("out/tables/top10_cited_P2.csv", index=False)
R["top10_cited_P2"] = pd.read_csv("out/tables/top10_cited_P2.csv").to_dict("records")
R["citations"] = dict(total=int(an.TC.sum()), mean=round(an.TC.mean(), 1), median=float(an.TC.median()),
                      h_index=int(sum(1 for i, c in enumerate(sorted(an.TC, reverse=True), 1) if c >= i)))

# ---------- 5. keywords ----------
import sys; sys.path.insert(0, "code"); import thesaurus as TH_
_raw = Counter()
for v in an.DE:
    for k in " ".join(lst(v)).split(";"):
        k = re.sub(r"\s+", " ", k.strip().lower())
        if k: _raw[k] += 1
_rows, RMAP = TH_.build_thesaurus(_raw)
pd.DataFrame(_rows).sort_values(["preferred_term", "n"], ascending=[True, False]).to_csv("out/tables/keyword_thesaurus.csv", index=False)
def kws(v):
    out = set()
    for k in " ".join(lst(v)).split(";"):
        k = re.sub(r"\s+", " ", k.strip().lower())
        if k and RMAP.get(k): out.add(RMAP[k])
    return out
an["KW"] = an.DE.apply(kws)
hasKW = an.DE.apply(lambda v: len(" ".join(lst(v)).strip()) > 0)   # records with author keywords
nP = an[hasKW].groupby("P").size()
c1 = Counter(k for s in an[hasKW & (an.P == "P1")].KW for k in s)
c2 = Counter(k for s in an[hasKW & (an.P == "P2")].KW for k in s)
rows = []
for k in set(c1) | set(c2):
    a, b = c1.get(k, 0), c2.get(k, 0)
    rows.append(dict(kw=k, P1=a, P2=b, P1_per1000=round(a / nP.P1 * 1000, 1), P2_per1000=round(b / nP.P2 * 1000, 1)))
K = pd.DataFrame(rows)
K["ratio"] = np.where((K.P1 > 0) & (K.P2 > 0), (K.P2 / nP.P2) / (K.P1 / nP.P1).where(K.P1 > 0, 1), ((K.P2 + .5) / nP.P2) / ((K.P1 + .5) / nP.P1))  # Haldane only if a cell is zero
K.sort_values("P2", ascending=False).to_csv("out/tables/keywords_all.csv", index=False)
R["kw_records_with_DE"] = {k: int(v) for k, v in nP.items()}
R["kw_top20_P1"] = K.sort_values("P1", ascending=False).head(20)[["kw", "P1", "P1_per1000"]].to_dict("records")
R["kw_top20_P2"] = K.sort_values("P2", ascending=False).head(20)[["kw", "P2", "P2_per1000"]].to_dict("records")
emer = K[(K.P2 >= 6)].copy()
emer["p"] = emer.apply(lambda r: fisher_exact([[r.P2, nP.P2 - r.P2], [r.P1, nP.P1 - r.P1]], alternative="greater")[1], axis=1)
emer = emer[(emer.ratio >= 2) & (emer.p < 0.01)].sort_values("ratio", ascending=False)
emer.to_csv("out/tables/keywords_emerging.csv", index=False)
R["kw_emerging"] = emer.head(25)[["kw", "P1", "P2", "P1_per1000", "P2_per1000", "ratio", "p"]].round(4).to_dict("records")
dec = K[(K.P1 >= 30)].copy(); dec = dec[dec.ratio <= 0.5].sort_values("ratio")
dec.to_csv("out/tables/keywords_declining.csv", index=False)
R["kw_declining"] = dec.head(15)[["kw", "P1", "P2", "P1_per1000", "P2_per1000", "ratio"]].round(3).to_dict("records")

# ---------- 6. predefined clinical themes ----------
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[-‐–]", " ", str(s or "").lower()))
txt = an.TI.map(norm) + " | " + an.AB.map(norm) + " | " + an.DE.apply(lambda v: norm(" ".join(lst(v))))
TH = {
 "Beta-3 agonists": r"mirabegron|vibegron|solabegron|beta ?3 adreno|beta ?\(3\)|β3|beta3|beta 3 agonist|beta 3 adrenergic",
 "Anticholinergic burden and cognition": None,
 "Tibial nerve stimulation": r"tibial nerve|tibial neuromodulation|\bptns\b|\bttns\b",
 "OnabotulinumtoxinA": r"botulinum|onabotulinum|\bbotox\b",
 "Sacral neuromodulation": r"sacral neuromodulation|sacral nerve stimulation|interstim|\bsnm\b",
}
ach = txt.str.contains(r"anticholinergic|antimuscarinic")
cog = txt.str.contains(r"dementia|cognit|anticholinergic burden|anticholinergic load|alzheimer")
for k, p in TH.items():
    an["TH_" + k] = (ach & cog) if p is None else txt.str.contains(p)
th_rows, th_test = [], []
for k in TH:
    s = an.groupby("Y")["TH_" + k].agg(["sum", "size"])
    s["per1000"] = s["sum"] / s["size"] * 1000
    for y, r in s.iterrows(): th_rows.append(dict(theme=k, year=y, n=int(r["sum"]), total=int(r["size"]), per1000=round(r.per1000, 1)))
    a = an[an.P == "P1"]["TH_" + k]; b = an[an.P == "P2"]["TH_" + k]
    chi = chi2_contingency([[a.sum(), len(a) - a.sum()], [b.sum(), len(b) - b.sum()]])
    th_test.append(dict(theme=k, P1_n=int(a.sum()), P1_per1000=round(a.mean() * 1000, 1), P2_n=int(b.sum()), P2_per1000=round(b.mean() * 1000, 1),
                        RR=round(b.mean() / a.mean(), 2) if a.mean() else None, p=chi[1]))
pd.DataFrame(th_rows).to_csv("out/tables/themes_by_year.csv", index=False)
TT = pd.DataFrame(th_test); TT.to_csv("out/tables/themes_period.csv", index=False)
R["themes_period"] = TT.to_dict("records")

# ---------- 7. history & doc types ----------
R["doctypes"] = an.DT.str.split(";").str[0].value_counts().to_dict()
R["first_year_records"] = an[an.Y == 2004].sort_values("TC", ascending=False).head(3)[["TI", "TC"]].to_dict("records")
R["languages"] = an.LA.value_counts().to_dict()

json.dump(R, open("data/results.json", "w"), indent=1, ensure_ascii=False, default=float)
an.to_pickle("data/analysis_enriched.pkl")
print(json.dumps({k: R[k] for k in ["annual", "citations", "MCP_rate", "MCP_p", "n_countries", "unknown_country", "n_journals", "kw_records_with_DE", "themes_period"]}, indent=1, ensure_ascii=False, default=float))
