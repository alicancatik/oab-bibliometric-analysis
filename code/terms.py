import pandas as pd, re, json
df=pd.read_pickle("data/records.pkl")
def j(v): return " ".join(v) if isinstance(v,list) else (v if isinstance(v,str) else "")
txt=(df["TI"].fillna("")+" || "+df["AB"].fillna("")+" || "+df["DE"].apply(j)).str.lower()
txt=txt.str.replace(r"[-‐–]", " ", regex=True).str.replace(r"\s+"," ",regex=True)
terms=[("overactive bladder*", r"overactive bladders?\w*"),
("overactive urinary bladder", r"overactive urinary bladders?"),
("urinary bladder overactive", r"urinary bladders?,? overactive"),
("bladder overactivity", r"bladders? overactivit(y|ies)"),
("bladder hyperactivity", r"bladders? hyperactivit(y|ies)"),
("urgency urinary incontinence", r"urgency urinary incontinences?"),
("urge urinary incontinence", r"urge urinary incontinences?"),
("urge incontinence", r"urge incontinences?")]
M=pd.DataFrame({t:txt.str.contains(p,regex=True) for t,p in terms})
any_=M.any(axis=1)
rows=[];cum=pd.Series(False,index=df.index)
for i,(t,_) in enumerate(terms,1):
    new=M[t]&~cum; cum=cum|M[t]
    only=M[t]&(M.sum(axis=1)==1)
    rows.append(dict(adim=i,terim=t,tek_basina=int(M[t].sum()),kumulatif=int(cum.sum()),ek=int(new.sum()),yalniz_bu_terim=int(only.sum())))
tab=pd.DataFrame(rows); print(tab.to_string(index=False))
print("matched any:",int(any_.sum()),"of",len(df))
nm=df[~any_]; print("unmatched sample:"); print(nm["TI"].head(15).to_string())
df["_matched"]=any_; df["_only_urge"]=M["urge incontinence"]&(M.sum(axis=1)==1)
for t,_ in terms: df["T_"+t]=M[t]
df.to_pickle("data/records.pkl"); tab.to_csv("data/term_contribution.csv",index=False)
