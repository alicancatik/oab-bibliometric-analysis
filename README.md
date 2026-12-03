# Aşırı aktif mesane araştırmaları 2004–2025: bibliyometrik analiz kodu ve türetilmiş veri

**Overactive bladder research 2004–2025: bibliometric analysis code and derived data**

Yazarlar / Authors: Ubeyd Sungur, Alican Çatık — Sağlık Bilimleri Üniversitesi, Bakırköy Dr. Sadi Konuk Eğitim ve Araştırma Hastanesi, Üroloji Kliniği, İstanbul

Bu depo, "Aşırı aktif mesane araştırmalarında küresel eğilimler ve dönemsel değişim (2004–2025): bibliyometrik analiz" çalışmasının analiz kodunu, analiz edilen kayıtların Web of Science erişim numaralarını, türetilmiş tabloları ve şekilleri içerir. Bu sürüm birinci revizyonda (Aralık 2026) kullanılan sürümdür.

This repository contains the analysis code, the Web of Science accession numbers (UT) of all analysed records, derived tables and figures. This is the version used for the first revision (December 2026).

## Veri kaynağı / Data source

- Web of Science Core Collection — SCI-EXPANDED + SSCI; arama tarihi / search date: 31 Ekim 2026
- Nihai sorgu / final query (Advanced Search):

```
(TI=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence") OR AB=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence") OR AK=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence")) AND PY=(2004-2025) AND DT=(Article OR Review) AND LA=(English)
```

| Adım / Step | Kayıt / Records |
| --- | --- |
| İlk arama, 8 terim (+ "urge incontinence") | 8.721 |
| Yalnızca "urge incontinence" ile gelen kayıtlar (çıkarıldı) | 708 |
| Nihai arama, 7 terim | 8.013 |
| Kesin yayın yılı 2026 (erken erişim 2025) | −57 |
| Geri çekilmiş yayınlar | −4 |
| **Analiz seti** | **7.952** (2004–2022: 6.514; 2023–2025: 1.438) |

Ham WoS kayıtları Clarivate lisans koşulları nedeniyle paylaşılmamıştır. Kayıtlar yukarıdaki sorguyla yeniden indirilebilir ("Plain text file", "Full Record and Cited References"); analiz edilen kayıtların erişim numaraları `data/derived/analysis_set_7952.csv` dosyasındadır.
Raw Web of Science records are not redistributed under the Clarivate licence; the exact set can be reconstructed from the accession numbers.

## İçerik / Contents

```
code/
  parse_wos.py          WoS düz metin dışa aktarımlarını tabloya çevirir
  build_analysis_set.py 7.952 kayıtlık analiz seti ve akış sayıları
  thesaurus.py          Yazar anahtar kelimesi eş anlamlılar sözlüğü (Ek Tablo S1)
  analysis.py           Yıllık eğilim, ülkeler, dergiler, atıflar, anahtar kelimeler, klinik temalar
  sensitivity_fdr.py    Anahtar kelime testleri, Benjamini–Hochberg
  extra_analyses.py     2020–2022 karşılaştırması, NHANES, ülke yıllık ortalamaları, derleme türleri
  revision.py           Yayın yılı kuralı, 2023 düşüşü, kesinlik GA'ları, tema RR/GA ve segmentli model, ülke farkları (Newcombe GA)
  networks.py           Anahtar kelime ağı (Leiden, 100 başlangıç), ülke işbirliği ağı, Kleinberg patlamaları
  sensitivity_rev.py    8 terimli set ile duyarlılık analizi
  reference_series.py   Referans seri: WoS Urology & Nephrology yıllık sayıları ve ülke payları (göreli pay, offset model)
  figures.py, flow.py   Şekiller
  terms.py, flow_sample.py  Terim katkısı tablosu; kesinlik örneklemi (seed 20261031) ve tarama formları
data/derived/           Türetilmiş tablolar (CSV/JSON), VOSviewer dosyaları, analiz setinin erişim numaraları, tarama ortak kararları
figures/                Şekiller (300 dpi PNG)
reporting/              BIBLIO kontrol listesi
```

## Çalıştırma / How to run

```bash
pip install -r requirements.txt
# raw/          : 8 terimli aramanın WoS dışa aktarımları (18 dosya, 8.721 kayıt)
# raw_urgeonly/ : yalnızca "urge incontinence" ile gelen 708 kayıt (2 dosya)
python code/build_analysis_set.py
python code/analysis.py
python code/sensitivity_fdr.py
python code/extra_analyses.py
python code/revision.py
python code/networks.py
python code/figures.py
python code/sensitivity_rev.py
python code/reference_series.py
```

Ortam / environment: Python 3.13, pandas 3.0, NumPy 2.5, SciPy 1.18, statsmodels 0.15, NetworkX 3.7, python-igraph 1.0, leidenalg 0.12, matplotlib 3.11.

Raporlama: BIBLIO (Montazeri ve ark., 2023) ve PRISMA-S.

## Lisans / Licence

Kod: MIT. Türetilmiş veri ve şekiller: CC BY 4.0.
