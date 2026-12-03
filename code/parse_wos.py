"""WoS plain-text (FN/VR) exports -> one deduplicated table.

Usage: python parse_wos.py raw/*.txt
Writes: data/records.parquet, data/records.csv, data/qc.txt
"""
import sys, re, glob, json
from pathlib import Path
import pandas as pd

MULTI = {"AU", "AF", "C1", "CR", "DE", "ID", "EM", "RI", "OI", "FU", "WC", "SC"}

def parse_file(path):
    recs, cur, tag = [], None, None
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n").rstrip("\r")
            if not line.strip():
                continue
            t = line[:2]
            if t == "ER":
                if cur: recs.append(cur)
                cur, tag = None, None
                continue
            if t in ("FN", "VR", "EF"):
                continue
            if line[:3] == "   " and cur is not None and tag:
                cur.setdefault(tag, []).append(line[3:])
                continue
            if re.match(r"^[A-Z][A-Z0-9] ", line) or re.match(r"^[A-Z][A-Z0-9]$", line):
                tag = t
                if t == "PT":
                    cur = {}
                if cur is None:
                    cur = {}
                cur.setdefault(tag, []).append(line[3:])
    return recs

def flatten(r):
    out = {}
    for k, v in r.items():
        if k in MULTI:
            out[k] = v  # keep list
        else:
            out[k] = " ".join(x.strip() for x in v).strip()
    return out

def main(paths):
    rows = []
    per_file = {}
    for p in sorted(paths):
        recs = parse_file(p)
        per_file[Path(p).name] = len(recs)
        for r in recs:
            d = flatten(r); d["_file"] = Path(p).name
            rows.append(d)
    df = pd.DataFrame(rows)
    n_raw = len(df)
    df = df.drop_duplicates(subset="UT", keep="first")
    Path("data").mkdir(exist_ok=True)
    qc = {
        "files": per_file,
        "raw_records": n_raw,
        "unique_UT": len(df),
        "duplicates_removed": n_raw - len(df),
        "PY_range": [df["PY"].min(), df["PY"].max()],
        "DT_counts": df["DT"].value_counts().to_dict(),
        "LA_counts": df["LA"].value_counts().to_dict(),
    }
    Path("data/qc.json").write_text(json.dumps(qc, indent=2, ensure_ascii=False))
    df.to_pickle("data/records.pkl")
    print(json.dumps(qc, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1:] or glob.glob("raw/*.txt"))
