"""Build the final analysis set from the WoS exports.
raw/                : 8-term search export (18 plain-text files, 8,721 records)
raw_urgeonly/       : WoS set '#1 NOT #2' = records retrieved only by "urge incontinence" (708)
Output: data/analysis.pkl (7,952 records), data/flow.json
"""
import json, importlib.util, glob
import pandas as pd
spec = importlib.util.spec_from_file_location("p", "code/parse_wos.py"); p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
rows = []
for f in sorted(glob.glob("raw/*.txt")):
    for r in p.parse_file(f): rows.append(p.flatten(r))
df = pd.DataFrame(rows).drop_duplicates("UT")
urge = {" ".join(r["UT"]).strip() for f in glob.glob("raw_urgeonly/*.txt") for r in p.parse_file(f)}
d7 = df[~df.UT.isin(urge)].copy()
y26 = d7.PY == "2026"; retr = d7.DT.str.contains("Retracted")
an = d7[~y26 & ~retr].copy()
flow = dict(wos_8term=len(df), urge_only_removed=len(urge), wos_7term=len(d7), excluded_PY2026=int(y26.sum()),
            excluded_retracted=int((retr & ~y26).sum()), analysis_set=len(an),
            period1=int((an.PY.astype(int) <= 2022).sum()), period2=int((an.PY.astype(int) >= 2023).sum()))
json.dump(flow, open("data/flow.json", "w"), indent=1); an.to_pickle("data/analysis.pkl"); print(flow)
