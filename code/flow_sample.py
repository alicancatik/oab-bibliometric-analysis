import pandas as pd, numpy as np, json
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Alignment, Font, PatternFill
df=pd.read_pickle("data/records.pkl")
n0=len(df)
y26=df.PY=="2026"
retr=df.DT.str.contains("Retracted")
flow=dict(wos_retrieved=n0, excluded_PY2026_early_access=int(y26.sum()),
          excluded_retracted=int((retr&~y26).sum()))
an=df[~y26 & ~retr].copy()
flow["analysis_set"]=len(an)
flow["period1_2004_2022"]=int((an.PY.astype(int)<=2022).sum())
flow["period2_2023_2025"]=int((an.PY.astype(int)>=2023).sum())
flow["urge_only_in_analysis"]=int(an._only_urge.sum())
print(json.dumps(flow,indent=2)); json.dump(flow,open("data/flow.json","w"),indent=2)
an.to_pickle("data/analysis.pkl")
rng=np.random.default_rng(20261031)
A=an.loc[rng.choice(an.index,200,replace=False)].assign(stratum="A: full set")
pool=an[an._only_urge & ~an.index.isin(A.index)]
B=pool.loc[rng.choice(pool.index,100,replace=False)].assign(stratum="B: urge incontinence only")
S=pd.concat([A,B]).sample(frac=1,random_state=7).reset_index(drop=True)
S["seq_no"]=range(1,len(S)+1)
S[["seq_no","UT","stratum"]].to_csv("data/sample_key.csv",index=False)  # hidden key
for who in ["Reviewer_1","Reviewer_2"]:
    wb=Workbook(); ws=wb.active; ws.title="Screening"
    hdr=["No","Title","Abstract","Year","Journal","Decision","Note"]; ws.append(hdr)
    for _,r in S.iterrows(): ws.append([r.seq_no,r.TI,r.get("AB",""),int(r.PY),r.SO,"",""])
    dv=DataValidation(type="list",formula1='"relevant,irrelevant,unsure"',allow_blank=True)
    ws.add_data_validation(dv); dv.add(f"F2:F{len(S)+1}")
    for c,w in zip("ABCDEFG",[6,50,90,6,25,14,25]): ws.column_dimensions[c].width=w
    for row in ws.iter_rows(min_row=2):
        for cell in row: cell.alignment=Alignment(wrap_text=True,vertical="top")
    for cell in ws[1]: cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDE6F0")
    ws.freeze_panes="B2"
    g=wb.create_sheet("Instructions")
    for line in ["Assess each record from its title and abstract, without seeing the other reviewer's decisions.",
      "relevant: the record is about overactive bladder (OAB) syndrome, urgency urinary incontinence (OAB wet) or their pathophysiology/treatment; experimental/animal studies included.",
      "irrelevant: OAB is mentioned only in passing; the topic is mainly stress incontinence, prolapse surgery, faecal incontinence, neurogenic bladder (without an OAB component), etc.",
      "unsure: records you cannot decide on; to be discussed at the consensus meeting.",
      "Choose from the drop-down list in the Decision column. 'Note' is optional."]:
        g.append([line])
    g.column_dimensions["A"].width=140
    wb.save(f"out/Screening_form_{who}.xlsx")
print(S.stratum.value_counts().to_string())
