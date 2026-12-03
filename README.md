# Overactive bladder research 2004–2025: bibliometric analysis code and derived data

This repository contains the analysis code, the Web of Science accession numbers (UT) of all analysed records, the derived tables and the figures for the study "Global trends and temporal shifts in overactive bladder research (2004–2025): a bibliometric analysis".

## Data source

- Web of Science Core Collection — Science Citation Index Expanded and Social Sciences Citation Index; search date: 31 October 2026
- Final query (Advanced Search):

```
(TI=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence") OR AB=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence") OR AK=("overactive bladder*" OR "overactive urinary bladder" OR "urinary bladder overactive" OR "bladder overactivity" OR "bladder hyperactivity" OR "urgency urinary incontinence" OR "urge urinary incontinence")) AND PY=(2004-2025) AND DT=(Article OR Review) AND LA=(English)
```

| Step | Records |
| --- | --- |
| Initial search, 8 terms (incl. "urge incontinence") | 8,721 |
| Records retrieved only by "urge incontinence" (removed) | 708 |
| Final search, 7 terms | 8,013 |
| Final publication year 2026 (early access in 2025) | −57 |
| Retracted publications | −4 |
| **Analysis set** | **7,952** (2004–2022: 6,514; 2023–2025: 1,438) |

Raw Web of Science records are not redistributed under the Clarivate licence. They can be downloaded again with the query above ("Plain text file", "Full Record and Cited References"); the accession numbers of the analysed records are in `data/derived/analysis_set_7952.csv`.

## Contents

```
code/
  parse_wos.py          Parses WoS plain-text exports into a table
  build_analysis_set.py Builds the 7,952-record analysis set and the flow counts
  thesaurus.py          Author keyword thesaurus (Supplementary Table S1)
  analysis.py           Annual output, countries, journals, citations, keywords, clinical themes
  sensitivity_fdr.py    Keyword tests with Benjamini–Hochberg correction
  extra_analyses.py     2020–2022 comparison, NHANES, annual country means, review types
  revision.py           Publication-year rule, 2023 dip, precision CIs, theme RRs and segmented models, country differences (Newcombe CIs)
  networks.py           Keyword co-occurrence map (Leiden, 100 starts), country collaboration network, Kleinberg bursts
  sensitivity_rev.py    Sensitivity analysis with the 8-term set
  reference_series.py   Reference series: WoS Urology & Nephrology annual counts and country shares (relative share, offset model)
  figures.py, flow.py   Figures
  terms.py, flow_sample.py  Term contribution table; precision sample (seed 20261031) and screening forms
data/derived/           Derived tables (CSV/JSON), VOSviewer files, accession numbers of the analysis set, screening consensus decisions
figures/                Figures 1–5 of the article (Figures 4 and 5 also as separate panels A/B) and two extra figures (300 dpi PNG)
reporting/              BIBLIO checklist
```

## How to run

```bash
pip install -r requirements.txt
# raw/          : WoS exports of the 8-term search (18 files, 8,721 records)
# raw_urgeonly/ : the 708 records retrieved only by "urge incontinence" (2 files)
python code/build_analysis_set.py
python code/analysis.py
python code/sensitivity_fdr.py
python code/extra_analyses.py
python code/revision.py
python code/networks.py
python code/figures.py
python code/flow.py
python code/sensitivity_rev.py
python code/reference_series.py
```

Environment: Python 3.13, pandas 3.0, NumPy 2.5, SciPy 1.18, statsmodels 0.15, NetworkX 3.7, python-igraph 1.0, leidenalg 0.12, matplotlib 3.11.

Reporting: BIBLIO (Montazeri et al., 2023) and PRISMA-S.

## Licence

Code: MIT. Derived data and figures: CC BY 4.0.
