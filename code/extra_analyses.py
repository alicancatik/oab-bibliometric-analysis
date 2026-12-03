"""Supplementary analyses reported in the text: theme sensitivity (P2 vs 2020-2022),
NHANES records by country, country annual means, international collaboration excluding NHANES,
review types. Requires data/analysis_enriched.pkl from analysis.py."""
import json, pandas as pd
from scipy.stats import chi2_contingency
an = pd.read_pickle("data/analysis_enriched.pkl"); out = {}
rows = []
for c in [c for c in an.columns if c.startswith("TH_")]:
    a = an[an.Y.between(2020, 2022)][c]; b = an[an.Y >= 2023][c]
    p = chi2_contingency([[a.sum(), len(a) - a.sum()], [b.sum(), len(b) - b.sum()]])[1]
    rows.append(dict(theme=c[3:], n_2020_22=int(a.sum()), per1000_2020_22=round(a.mean() * 1000, 1), n_P2=int(b.sum()),
                     per1000_P2=round(b.mean() * 1000, 1), RR=round(b.mean() / a.mean(), 2), p=round(p, 3)))
pd.DataFrame(rows).to_csv("out/tables/themes_sensitivity_2020_22.csv", index=False)
txt = (an.TI.fillna("") + " " + an.AB.fillna("")).str.lower()
nh = txt.str.contains("nhanes|national health and nutrition examination")
out["nhanes_by_period"] = an[nh].groupby("P").size().to_dict()
out["nhanes_P2_by_country"] = an[nh & (an.P == "P2")].CC.value_counts().head(5).to_dict()
p2x = an[(an.P == "P2") & ~nh]
out["china_share_P2_excl_nhanes"] = round((p2x.CC == "China").mean() * 100, 1)
out["MCP_P2_excl_nhanes"] = round(p2x.MCP.mean() * 100, 1)
t = an.groupby(["CC", "P"]).size().unstack(fill_value=0)
out["country_annual_mean"] = {c: [round(t.loc[c, "P1"] / 19, 1), round(t.loc[c, "P2"] / 3, 1)] for c in ["USA", "Japan", "UK", "Netherlands", "China", "Türkiye"]}
rv = an[an.DT.str.startswith("Review")]; s = (rv.TI.fillna("") + " " + rv.AB.fillna("").str[:400]).str.lower()
sr = s.str.contains("systematic review|meta-analy|meta analy|network meta")
out["reviews_SR_MA"] = {p: [int((sr & (rv.P == p)).sum()), int((rv.P == p).sum())] for p in ["P1", "P2"]}
json.dump(out, open("data/extra_results.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(out, ensure_ascii=False))
