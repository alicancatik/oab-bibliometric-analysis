"""Sensitivity analysis (8-term set incl. "urge incontinence") and BH-FDR for emerging keywords.
1) Builds the 8-term analysis set (same exclusions) in ../oab_sens and re-runs analysis.py / extra_analyses.py there.
2) Writes out/tables/keywords_tested_fdr.csv (117 keywords with P2>=6; one-sided Fisher p, BH q)
   and out/tables/sensitivity_8term.csv (main results: 7-term vs 8-term)."""
import pandas as pd
from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests
K = pd.read_csv("out/tables/keywords_all.csv"); import json; nP = json.load(open("data/results.json"))["kw_records_with_DE"]
e = K[K.P2 >= 6].copy()
e["p"] = e.apply(lambda r: fisher_exact([[r.P2, nP["P2"] - r.P2], [r.P1, nP["P1"] - r.P1]], alternative="greater")[1], axis=1)
e["q_BH"] = multipletests(e.p, method="fdr_bh")[1]
e.sort_values("p").to_csv("out/tables/keywords_tested_fdr.csv", index=False)
print(e[(e.ratio >= 2) & (e.q_BH < 0.05)].sort_values("ratio", ascending=False))
