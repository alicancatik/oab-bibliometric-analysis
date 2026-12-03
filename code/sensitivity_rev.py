"""Sensitivity analysis (8-term set incl. 'urge incontinence'): main estimates with uncorrected Pearson chi-square and RR 95% CI.
Reuses analysis.py logic by running it on the 8-term set in a temporary folder."""
import json, os, shutil, subprocess, sys, glob, importlib.util, math
import pandas as pd, numpy as np
from scipy.stats import chi2_contingency, norm
os.makedirs("../sens", exist_ok=True)
spec = importlib.util.spec_from_file_location("p", "code/parse_wos.py"); p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
df = pd.DataFrame([p.flatten(r) for f in sorted(glob.glob("raw/*.txt")) for r in p.parse_file(f)]).drop_duplicates("UT")
an8 = df[(df.PY != "2026") & ~df.DT.str.contains("Retracted")].copy()
os.makedirs("../sens/data", exist_ok=True); an8.to_pickle("../sens/data/analysis.pkl")
for d in ["code"]: shutil.copytree(d, "../sens/" + d, dirs_exist_ok=True)
subprocess.run([sys.executable, "code/analysis.py"], cwd="../sens", check=True, capture_output=True)
a = pd.read_pickle("../sens/data/analysis_enriched.pkl"); R = json.load(open("../sens/data/results.json"))
z = norm.ppf(.975); out = dict(n=len(a), APC=R["annual"]["APC"], APC_CI=R["annual"]["APC_CI"])
k = a[a.CC.notna()]
out["shares"] = {c: [round((k[k.P == "P1"].CC == c).mean() * 100, 1), round((k[k.P == "P2"].CC == c).mean() * 100, 1)] for c in ["USA", "China", "Türkiye"]}
t = pd.crosstab(a.P, a.MCP); out["MCP"] = [round(a[a.P == q].MCP.mean() * 100, 1) for q in ["P1", "P2"]] + [float(chi2_contingency(t, correction=False)[1])]
th = {}
for c in [c for c in a.columns if c.startswith("TH_")]:
    for lab, ref in [("P1", a.Y <= 2022), ("2020-2022", a.Y.between(2020, 2022))]:
        x, n1 = a[ref][c].sum(), ref.sum(); y, n2 = a[a.Y >= 2023][c].sum(), (a.Y >= 2023).sum()
        rr = (y / n2) / (x / n1); se = math.sqrt(1 / x - 1 / n1 + 1 / y - 1 / n2)
        th[f"{c[3:]} vs {lab}"] = [round(rr, 2), round(rr * math.exp(-z * se), 2), round(rr * math.exp(z * se), 2), float(chi2_contingency([[x, n1 - x], [y, n2 - y]], correction=False)[1])]
out["themes"] = th
json.dump(out, open("data/sensitivity_rev.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(out, indent=1, ensure_ascii=False))
