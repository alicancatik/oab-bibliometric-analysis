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
A=an.loc[rng.choice(an.index,200,replace=False)].assign(katman="A: tüm set")
pool=an[an._only_urge & ~an.index.isin(A.index)]
B=pool.loc[rng.choice(pool.index,100,replace=False)].assign(katman="B: yalnız urge incontinence")
S=pd.concat([A,B]).sample(frac=1,random_state=7).reset_index(drop=True)
S["SiraNo"]=range(1,len(S)+1)
S[["SiraNo","UT","katman"]].to_csv("data/sample_key.csv",index=False)  # hidden key
for who in ["Degerlendirici_1","Degerlendirici_2"]:
    wb=Workbook(); ws=wb.active; ws.title="Tarama"
    hdr=["Sıra","Başlık","Özet","Yıl","Dergi","Karar","Not"]; ws.append(hdr)
    for _,r in S.iterrows(): ws.append([r.SiraNo,r.TI,r.get("AB",""),int(r.PY),r.SO,"",""])
    dv=DataValidation(type="list",formula1='"İlgili,İlgisiz,Emin değilim"',allow_blank=True)
    ws.add_data_validation(dv); dv.add(f"F2:F{len(S)+1}")
    for c,w in zip("ABCDEFG",[6,50,90,6,25,14,25]): ws.column_dimensions[c].width=w
    for row in ws.iter_rows(min_row=2):
        for cell in row: cell.alignment=Alignment(wrap_text=True,vertical="top")
    for cell in ws[1]: cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDE6F0")
    ws.freeze_panes="B2"
    g=wb.create_sheet("Yönerge")
    for line in ["Her kaydı başlık ve özete bakarak değerlendirin; diğer değerlendiricinin kararlarını görmeden doldurun.",
      "İlgili: Kayıt aşırı aktif mesane (OAB) sendromu, sıkışma tipi idrar kaçırma (ıslak OAB) veya bunların patofizyolojisi/tedavisi üzerinedir; deneysel/hayvan çalışmaları da dahildir.",
      "İlgisiz: OAB yalnızca geçerken anılıyor; konu esas olarak stres tipi inkontinans, prolapsus cerrahisi, fekal inkontinans, nörojenik mesane (OAB bileşeni olmadan) vb.",
      "Emin değilim: Karar veremediğiniz kayıtlar; uzlaşı toplantısında konuşulacak.",
      "Karar sütunundaki açılır listeden seçim yapın. 'Not' isteğe bağlıdır."]:
        g.append([line])
    g.column_dimensions["A"].width=140
    wb.save(f"out/Tarama_Formu_{who}.xlsx")
print(S.katman.value_counts().to_string())
