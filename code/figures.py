import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#8a8a85", "axes.labelcolor": "#3d3d3a", "xtick.color": "#5c5c57", "ytick.color": "#5c5c57",
                     "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "axes.axisbelow": True})
BLUE, ORANGE, AQUA, YELLOW, MAG = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
INK, MUTED = "#1f1f1d", "#6b6b66"

# Figure 1: annual output
yr = pd.read_csv("out/tables/annual.csv", index_col=0)["n"]
fig, ax = plt.subplots(figsize=(7.2, 3.4))
cols = [BLUE if y <= 2022 else ORANGE for y in yr.index]
ax.bar(yr.index, yr.values, color=cols, width=0.78, edgecolor="white", linewidth=1)
ax.axvline(2022.5, color=MUTED, lw=0.8, ls="--")
ax.text(2013, yr.max() * 1.22, "Dönem 1 (2004–2022): 6.514 yayın", ha="center", color=INK, fontsize=8.5)
ax.text(2024, yr.max() * 1.19, "Dönem 2\n1.438 yayın", ha="center", color=INK, fontsize=8.5)
for y in yr.index: ax.text(y, yr[y] + 6, str(yr[y]), ha="center", va="bottom", fontsize=6.3, color=MUTED, rotation=90)
import statsmodels.api as sm
Xn = sm.add_constant(np.arange(len(yr), dtype=float))
nbm = sm.GLM(yr.values.astype(float), Xn, family=sm.families.NegativeBinomial(alpha=0.01)).fit()
ax.plot(yr.index, nbm.fittedvalues, color=INK, lw=1.1, ls="-", label="Negatif binom eğilim (%4,8/yıl)")
ax.legend(frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(0.0, 0.9))
ax.set_ylim(0, yr.max() * 1.3); ax.set_xlim(2003.3, 2025.7)
ax.set_xticks(range(2004, 2026, 2)); ax.set_ylabel("Yayın sayısı"); ax.grid(axis="x", visible=False)
fig.tight_layout(); fig.savefig("out/fig/Sekil2_yillik.png", dpi=300); plt.close()

# Figure 2: themes per 1000 publications: unsmoothed annual values (points) + binomial spline fit (line, 95% CI band)
import json as _json
T = pd.read_csv("out/tables/themes_by_year.csv"); SPL = _json.load(open("data/revision_results.json"))["themes_spline"]
order = ["Beta-3 agonistleri", "Onabotulinumtoksin A", "Sakral nöromodülasyon", "Tibial sinir stimülasyonu", "Antikolinerjik yük ve biliş"]
colors = dict(zip(order, [BLUE, ORANGE, AQUA, YELLOW, MAG])); marks = dict(zip(order, ["o", "s", "^", "D", "v"]))
fig, ax = plt.subplots(figsize=(7.2, 4.1))
YY = np.arange(2004, 2026)
for k in order:
    s_ = T[T.tema == k].set_index("yil")
    ax.scatter(s_.index, s_.per1000, color=colors[k], marker=marks[k], s=13, alpha=0.75, edgecolor="none", zorder=3)
    f = SPL[k]
    ax.fill_between(YY, f["lo"], f["hi"], color=colors[k], alpha=0.12, lw=0, zorder=1)
    ax.plot(YY, f["fit"], color=colors[k], lw=1.8, zorder=2)
    dy = {"Sakral nöromodülasyon": 5, "Tibial sinir stimülasyonu": -5, "Onabotulinumtoksin A": 4, "Beta-3 agonistleri": 0}.get(k, 0)
    ax.annotate(k, (2025, f["fit"][-1]), xytext=(6, dy), textcoords="offset points", va="center", fontsize=8, color=INK)
ax.axvline(2022.5, color=MUTED, lw=0.8, ls="--")
ax.set_xlim(2003.5, 2030.5); ax.set_xticks(range(2004, 2026, 3))
ax.set_ylabel("1.000 OAB yayını başına yayın"); ax.grid(axis="x", visible=False)
ax.spines["bottom"].set_bounds(2004, 2025)
fig.tight_layout(); fig.savefig("out/fig/Sekil4_temalar.png", dpi=300); plt.close()

# Figure 3: country share P1 vs P2 (dumbbell), top 10 by total
TR = {"USA":"ABD","Japan":"Japonya","UK":"Birleşik Krallık","China":"Çin","South Korea":"Güney Kore","Taiwan":"Tayvan","Türkiye":"Türkiye","Italy":"İtalya","Canada":"Kanada","Netherlands":"Hollanda"}
C = pd.read_csv("out/tables/countries.csv", index_col=0).head(10).iloc[::-1]; C.index=[TR.get(c,c) for c in C.index]
fig, ax = plt.subplots(figsize=(6.2, 3.8))
yy = np.arange(len(C))
for i, (c, r) in enumerate(C.iterrows()):
    ax.plot([r["P1_%"], r["P2_%"]], [i, i], color="#c9c8c2", lw=2, zorder=1)
ax.scatter(C["P1_%"], yy, color=BLUE, s=42, zorder=2, label="Dönem 1 (2004–2022)", edgecolor="white", linewidth=1.2)
ax.scatter(C["P2_%"], yy, color=ORANGE, s=42, zorder=3, marker="s", label="Dönem 2 (2023–2025)", edgecolor="white", linewidth=1.2)
ax.set_yticks(yy); ax.set_yticklabels(C.index); ax.set_xlabel("Sorumlu yazar ülkesine göre yayın payı (%)")
ax.grid(axis="y", visible=False); ax.legend(frameon=False, loc="lower right", fontsize=8)
for i, (c, r) in enumerate(C.iterrows()):
    if c in ("Çin", "ABD", "Birleşik Krallık", "Türkiye", "Hollanda"):
        ax.annotate(f"{r['P1_%']:.1f} → {r['P2_%']:.1f}", (max(r['P1_%'], r['P2_%']), i), xytext=(8, 0), textcoords="offset points", va="center", fontsize=7.5, color=MUTED)
fig.tight_layout(); fig.savefig("out/fig/Sekil3_ulkeler.png", dpi=300); plt.close()
print("ok")
