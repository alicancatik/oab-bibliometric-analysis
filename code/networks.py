"""Science-mapping analyses: keyword co-occurrence map, country collaboration network,
Kleinberg burst detection for keywords and cited references, most co-cited references.
Requires data/analysis_enriched.pkl (from analysis.py).
Outputs: out/tables/*.csv, out/fig/Figure4-5*.png, out/vosviewer/*.txt (VOSviewer map/network files)
"""
import random
import re, json, math
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np, pandas as pd, networkx as nx, igraph as ig, leidenalg as la
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm, colors as mcolors

Path("out/vosviewer").mkdir(parents=True, exist_ok=True)
an = pd.read_pickle("data/analysis_enriched.pkl")
YEARS = list(range(2004, 2026))
R = {}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#8a5cd6", "#6b6b66", "#9c5b2e"]
INK, MUTED = "#1f1f1d", "#6b6b66"
SEARCH = {"overactive bladder", "urgency urinary incontinence"}   # retrieval terms: co-occur with everything

# ---------------- association strength + Leiden (VOSviewer approach) ----------------
def build_graph(sets, min_occ):
    occ = Counter(k for s in sets for k in s)
    keep = {k for k, v in occ.items() if v >= min_occ}
    co = Counter()
    for s in sets:
        s = sorted(set(s) & keep)
        for a, b in combinations(s, 2): co[(a, b)] += 1
    co = Counter(dict(sorted(co.items())))  # deterministic edge order (string hashing is randomised)
    nodes = sorted(keep, key=lambda k: (-occ[k], k))
    tot = {k: 0 for k in nodes}
    for (a, b), c in co.items(): tot[a] += c; tot[b] += c
    return nodes, occ, co, tot

def leiden_vos(nodes, co, tot, resolution=1.0, seed=42):
    idx = {k: i for i, k in enumerate(nodes)}
    edges = [(idx[a], idx[b]) for (a, b) in co]
    m2 = sum(tot.values())
    w = [c / (tot[a] * tot[b]) * m2 if tot[a] and tot[b] else 0 for (a, b), c in co.items()]  # association strength
    g = ig.Graph(n=len(nodes), edges=edges); g.es["weight"] = w
    # VOSviewer-style random starts: keep the partition with the highest quality among 100 starts
    runs = [la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=resolution, seed=sd) for sd in range(1, 101)]
    qual = [pt.quality() for pt in runs]
    part = runs[int(np.argmax(qual))]
    memb = part.membership
    global LAST_RUNS
    LAST_RUNS = (runs, qual)
    # relabel clusters by size
    order = [c for c, _ in Counter(memb).most_common()]
    remap = {c: i + 1 for i, c in enumerate(order)}
    G = nx.Graph()
    for k in nodes: G.add_node(k)
    for ((a, b), c), ww in zip(co.items(), w):
        G.add_edge(a, b, count=c, assoc=ww)
    # layout: Fruchterman-Reingold on association strength, with intra-cluster edges up-weighted so clusters sit together
    cl = [remap[m] for m in memb]
    lw = [math.log1p(x) * (3.0 if cl[a] == cl[b] else 1.0) for (a, b), x in zip(edges, w)]
    random.seed(seed); ig.set_random_number_generator(random)  # igraph layout uses its own RNG
    lay = g.layout_fruchterman_reingold(weights=lw, niter=3000, seed=np.random.RandomState(seed).rand(len(nodes), 2).tolist())
    pos = {k: tuple(lay[idx[k]]) for k in nodes}
    global LAST_G, LAST_MEMB
    LAST_G, LAST_MEMB = g, memb
    return {k: remap[memb[idx[k]]] for k in nodes}, pos, G

def write_vosviewer(prefix, nodes, occ, clus, pos, co, extra=None):
    rows = []
    for i, k in enumerate(nodes, 1):
        r = dict(id=i, label=k, x=round(pos[k][0], 4), y=round(pos[k][1], 4), cluster=clus[k], **{"weight<Occurrences>": occ[k]})
        if extra: r.update({f"score<{extra[0]}>": round(extra[1][k], 2)})
        rows.append(r)
    pd.DataFrame(rows).to_csv(f"out/vosviewer/{prefix}_map.txt", sep="\t", index=False)
    idx = {k: i for i, k in enumerate(nodes, 1)}
    pd.DataFrame([(idx[a], idx[b], c) for (a, b), c in co.items()]).to_csv(f"out/vosviewer/{prefix}_network.txt", sep="\t", index=False, header=False)

def draw_network(ax, nodes, occ, pos, G, color_of, n_labels, edge_top=400, size_k=0.9, force=()):
    es = sorted(G.edges(data=True), key=lambda e: -e[2]["count"])[:edge_top]
    for a, b, d in es:
        ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color="#c9c8c2", lw=0.25 + 1.2 * d["count"] / es[0][2]["count"], alpha=0.55, zorder=1)
    xs = np.array([pos[k][0] for k in nodes]); ys = np.array([pos[k][1] for k in nodes])
    sz = np.array([occ[k] for k in nodes]); sz = 18 + size_k * 900 * (sz / sz.max()) ** 0.8
    ax.scatter(xs, ys, s=sz, c=[color_of(k) for k in nodes], edgecolor="white", linewidth=0.8, zorder=2)
    xr = xs.max() - xs.min(); yr_ = ys.max() - ys.min()
    placed = []
    for k in [f for f in force if f in pos] + sorted([n for n in nodes if n not in force], key=lambda k: -occ[k]):
        if len(placed) >= n_labels and k not in force: break
        x, y = pos[k]
        if any(abs(x - a) < (len(k) + la_) * 0.0052 * xr and abs(y - b) < 0.034 * yr_ for a, b, la_ in placed): continue
        placed.append((x, y, len(k)))
        ax.text(x, y, k, fontsize=6.2, ha="center", va="center", color=INK, zorder=3,
                bbox=dict(boxstyle="round,pad=0.12", fc=(1, 1, 1, 0.65), ec="none"))
    ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]

# ---------------- 1. keyword co-occurrence ----------------
kwsets = [set(s) - SEARCH for s in an.KW]
years = an.Y.values
nodes, occ, co, tot = build_graph(kwsets, min_occ=15)
clus, pos, G = leiden_vos(nodes, co, tot, resolution=1.0)
# modularity and stability across random seeds
kw_g, kw_memb = LAST_G, LAST_MEMB
mod = kw_g.modularity(kw_memb, weights="weight")
runs, qual = LAST_RUNS
stab = []
for b in range(10):   # 10 independent best-of-10 searches compared with the final (best-of-100) partition
    i = 10 * b + int(np.argmax(qual[10 * b:10 * b + 10]))
    stab.append((ig.compare_communities(kw_memb, runs[i].membership, method="nmi"), ig.compare_communities(kw_memb, runs[i].membership, method="ari"), len(set(runs[i].membership))))
stab = np.array(stab)
R["keyword_partition"] = dict(modularity=round(mod, 3), starts=100, blocks=10, nmi_median=round(float(np.median(stab[:, 0])), 3), nmi_min=round(float(stab[:, 0].min()), 3),
                              ari_median=round(float(np.median(stab[:, 1])), 3), ari_min=round(float(stab[:, 1].min()), 3),
                              n_clusters_range=[int(stab[:, 2].min()), int(stab[:, 2].max())], identical_blocks=int((stab[:, 1] > 0.9999).sum()))
avg_year = {k: float(np.mean([y for s, y in zip(kwsets, years) if k in s])) for k in nodes}
write_vosviewer("keywords", nodes, occ, clus, pos, co, extra=("Avg. pub. year", avg_year))
kwtab = pd.DataFrame([dict(keyword=k, occurrences=occ[k], total_link_strength=tot[k], cluster=clus[k], avg_pub_year=round(avg_year[k], 1)) for k in nodes])
kwtab.sort_values(["cluster", "occurrences"], ascending=[True, False]).to_csv("out/tables/keyword_clusters.csv", index=False)
R["keyword_map"] = dict(n_nodes=len(nodes), n_links=len(co), min_occ=15, n_clusters=int(max(clus.values())),
                        clusters={int(c): kwtab[kwtab.cluster == c].sort_values("occurrences", ascending=False).keyword.head(8).tolist() for c in sorted(set(clus.values()))},
                        cluster_sizes={int(c): int((kwtab.cluster == c).sum()) for c in sorted(set(clus.values()))},
                        newest=kwtab.sort_values("avg_pub_year", ascending=False).head(12)[["keyword", "occurrences", "avg_pub_year"]].to_dict("records"))

fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.2))
FORCE = ("nhanes", "cross-sectional study", "vibegron", "frailty")
draw_network(axes[0], nodes, occ, pos, G, lambda k: CAT[(clus[k] - 1) % len(CAT)], n_labels=40, force=FORCE)
axes[0].set_title("A. Clusters (Leiden)", loc="left", fontsize=9, color=INK)
CL_TR = {1: "Advanced therapies, neurogenic bladder", 2: "Pharmacotherapy (antimuscarinics, β3)", 3: "Basic science, IC/BPS, microbiome",
         4: "Pelvic floor, incontinence, quality of life", 5: "Male LUTS/BPH, metabolic risk", 6: "Nocturia, epidemiology, NHANES",
         7: "Menopause and sexual function"}
handles = [plt.Line2D([], [], marker="o", ls="", color=CAT[(c - 1) % len(CAT)], label=f"{c}. {CL_TR.get(c, '')}") for c in sorted(set(clus.values()))]
fig.legend(handles=handles, frameon=False, fontsize=7, loc="lower center", ncol=4, bbox_to_anchor=(0.45, 0.0))
YMIN, YMAX = math.floor(min(avg_year.values())), math.ceil(max(avg_year.values()))
norm = mcolors.Normalize(vmin=YMIN, vmax=YMAX); cmap = matplotlib.colormaps["viridis"]
draw_network(axes[1], nodes, occ, pos, G, lambda k: cmap(norm(avg_year[k])), n_labels=40, force=FORCE)
axes[1].set_title("B. Average publication year", loc="left", fontsize=9, color=INK)
cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), ax=axes[1], fraction=0.035, pad=0.01); cb.set_label("Average publication year", fontsize=7); cb.ax.tick_params(labelsize=7)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig("out/fig/Figure4_keyword_network.png", dpi=300); plt.close()
# separate panels (journal requires subunits as separate files)
fig, ax = plt.subplots(figsize=(7.2, 6.6))
draw_network(ax, nodes, occ, pos, G, lambda k: CAT[(clus[k] - 1) % len(CAT)], n_labels=40, force=FORCE)
fig.legend(handles=handles, frameon=False, fontsize=7, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.0))
fig.tight_layout(rect=(0, 0.12, 1, 1)); fig.savefig("out/fig/Figure4A_keyword_clusters.png", dpi=300); plt.close()
fig, ax = plt.subplots(figsize=(7.2, 6.0))
draw_network(ax, nodes, occ, pos, G, lambda k: cmap(norm(avg_year[k])), n_labels=40, force=FORCE)
cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, fraction=0.035, pad=0.01); cb.set_label("Average publication year", fontsize=7); cb.ax.tick_params(labelsize=7)
fig.tight_layout(); fig.savefig("out/fig/Figure4B_keyword_time_overlay.png", dpi=300); plt.close()

# ---------------- 2. country collaboration ----------------
csets = [s for s in an.CALL]
cn, cocc, cco, ctot = build_graph(csets, min_occ=30)
cclus, cpos, CG = leiden_vos(cn, cco, ctot, resolution=1.0)
write_vosviewer("countries", cn, cocc, cclus, cpos, cco)
pairs = sorted(cco.items(), key=lambda x: -x[1])[:15]
pd.DataFrame([dict(country_a=a, country_b=b, co_authored_docs=c) for (a, b), c in pairs]).to_csv("out/tables/country_pairs.csv", index=False)
R["country_network"] = dict(n_countries=len(cn), n_links=len(cco), min_docs=30, n_clusters=int(max(cclus.values())),
                            top_pairs=[f"{a}–{b} ({c})" for (a, b), c in pairs[:8]],
                            link_strength_top=sorted(((k, v) for k, v in ctot.items()), key=lambda x: -x[1])[:8])

# ---------------- 3. Kleinberg bursts (keywords) ----------------
from scipy.stats import binom
def kleinberg(r, d, s=2.0, gamma=1.0):
    """Two-state batched Kleinberg (2003) burst detection, as in CiteSpace.
    Returns [(begin_idx, end_idx, weight)]; weight = sum over burst of cost(base) - cost(burst)."""
    r = np.asarray(r, float); d = np.asarray(d, float); n = len(r)
    p0 = r.sum() / d.sum(); p1 = min(s * p0, 0.9999)
    ok = d > 0
    c0 = np.where(ok, -binom.logpmf(r, d, p0), 0.0); c1 = np.where(ok, -binom.logpmf(r, d, p1), 0.0)
    up = gamma * math.log(n)
    cost = np.zeros((n, 2)); back = np.zeros((n, 2), int)
    cost[0] = [c0[0], c1[0] + up]
    for t in range(1, n):
        a = [cost[t-1, 0], cost[t-1, 1]]
        cost[t, 0] = min(a) + c0[t]; back[t, 0] = int(np.argmin(a))
        b = [cost[t-1, 0] + up, cost[t-1, 1]]
        cost[t, 1] = min(b) + c1[t]; back[t, 1] = int(np.argmin(b))
    q = np.zeros(n, int); q[-1] = int(np.argmin(cost[-1]))
    for t in range(n - 1, 0, -1): q[t-1] = back[t, q[t]]
    out, t = [], 0
    while t < n:
        if q[t] == 1:
            b = t
            while t + 1 < n and q[t+1] == 1: t += 1
            out.append((b, t, float((c0[b:t+1] - c1[b:t+1]).sum())))
        t += 1
    return out

d_kw = an[an.KW.apply(len) > 0].groupby("Y").size().reindex(YEARS, fill_value=0)
allk = Counter(k for s in an.KW for k in s)
rows = []
for k, n in allk.items():
    if n < 10 or k in SEARCH: continue
    r = an[an.KW.apply(lambda s: k in s)].groupby("Y").size().reindex(YEARS, fill_value=0)
    try: bs = kleinberg(r.values, d_kw.values)
    except Exception: continue
    for b0, b1, w in bs:
        rows.append(dict(keyword=k, n=n, begin=YEARS[b0], end=YEARS[b1], strength=round(w, 2)))
KB = pd.DataFrame(rows).sort_values("strength", ascending=False)
KB.to_csv("out/tables/keyword_bursts.csv", index=False)
R["keyword_bursts_top20"] = KB.head(20).to_dict("records")
R["keyword_bursts_active_2025"] = KB[KB.end == 2025].head(15).to_dict("records")

# ---------------- 4. cited references: most co-cited + bursts ----------------
def ref_key(s):
    s = s.strip()
    m = re.search(r"DOI \[?(?:DOI )?(10\.[^\],\s]+)", s, re.I)
    if m: return "doi:" + m.group(1).lower().rstrip(".")
    parts = [p.strip() for p in s.split(",")]
    return ", ".join(parts[:4]).lower() if len(parts) >= 3 else None
def ref_label(s):
    p = [x.strip() for x in s.split(",") if not x.strip().startswith("DOI")]
    return ", ".join(p[:3])
cites = []
for crs, y in zip(an.CR, an.Y):
    seen = set()
    for c in (crs if isinstance(crs, list) else []):
        k = ref_key(c)
        if k and k not in seen: seen.add(k); cites.append((k, y, c))
C = pd.DataFrame(cites, columns=["key", "Y", "raw"])
lab = C.groupby("key").raw.agg(lambda x: Counter(x).most_common(1)[0][0])
lc = C.groupby("key").size().sort_values(ascending=False)
top_cocited = pd.DataFrame(dict(reference=[ref_label(lab[k]) for k in lc.index[:20]], key=lc.index[:20], local_citations=lc.values[:20]))
top_cocited.to_csv("out/tables/top_cocited_references.csv", index=False)
R["top_cocited"] = top_cocited.head(10)[["reference", "local_citations"]].to_dict("records")
d_ref = an.groupby("Y").size().reindex(YEARS, fill_value=0)
rows = []
for k in lc.index[lc.values >= 40]:
    r = C[C.key == k].groupby("Y").size().reindex(YEARS, fill_value=0)
    try: bs = kleinberg(r.values, d_ref.values)
    except Exception: continue
    for b0, b1, w in bs: rows.append(dict(reference=ref_label(lab[k]), key=k, local_citations=int(lc[k]), begin=YEARS[b0], end=YEARS[b1], strength=round(w, 2)))
RB = pd.DataFrame(rows).sort_values("strength", ascending=False)
RB.to_csv("out/tables/reference_bursts.csv", index=False)
R["reference_bursts_top15"] = RB.head(15).drop(columns="key").to_dict("records")
R["reference_bursts_active_2025"] = RB[RB.end == 2025].head(10).drop(columns="key").to_dict("records")

# ---------------- burst figure (CiteSpace style) ----------------
def burst_panel(ax, df, labelcol, title):
    df = df.head(20).iloc[::-1]
    for i, (_, r) in enumerate(df.iterrows()):
        ax.plot([2004, 2025.9], [i, i], color="#dcdbd5", lw=5, solid_capstyle="butt")
        ax.plot([r.begin, r.end + 0.9], [i, i], color="#d14b2a", lw=5, solid_capstyle="butt")
        ax.text(2026.3, i, f"{r.strength:.1f}", va="center", fontsize=6.8, color=MUTED)
    ax.set_yticks(range(len(df))); ax.set_yticklabels([str(x)[:48] for x in df[labelcol]], fontsize=6.8)
    ax.set_xlim(2003.6, 2027.6); ax.set_xticks(range(2004, 2026, 3)); ax.tick_params(axis="x", labelsize=7)
    for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0); ax.set_title(title, loc="left", fontsize=9, color=INK)
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), gridspec_kw=dict(width_ratios=[1, 1.15]))
burst_panel(axes[0], KB, "keyword", "A. Keywords")
burst_panel(axes[1], RB, "reference", "B. Cited references")
fig.text(0.99, 0.01, "Red: burst period · number on the right: burst strength (Kleinberg)", ha="right", fontsize=7, color=MUTED)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig("out/fig/Figure5_bursts.png", dpi=300); plt.close()
for df_, col_, name_, w_ in [(KB, "keyword", "Figure5A_keyword_bursts", 5.6), (RB, "reference", "Figure5B_reference_bursts", 6.4)]:
    fig, ax = plt.subplots(figsize=(w_, 5.4))
    burst_panel(ax, df_, col_, "")
    fig.text(0.99, 0.01, "Red: burst period · number on the right: burst strength (Kleinberg)", ha="right", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(f"out/fig/{name_}.png", dpi=300); plt.close()

# ---------------- country network figure ----------------
TR = {}  # English country names kept as in WoS
CGr = nx.relabel_nodes(CG, lambda k: TR.get(k, k)); cpos2 = {TR.get(k, k): v for k, v in cpos.items()}
cn2 = [TR.get(k, k) for k in cn]; cocc2 = {TR.get(k, k): v for k, v in cocc.items()}; cclus2 = {TR.get(k, k): v for k, v in cclus.items()}
fig, ax = plt.subplots(figsize=(7.2, 5.6))
draw_network(ax, cn2, cocc2, cpos2, CGr, lambda k: CAT[(cclus2[k] - 1) % len(CAT)], n_labels=len(cn2), edge_top=250, size_k=1.2)
fig.tight_layout(); fig.savefig("out/fig/Extra_country_collaboration.png", dpi=300); plt.close()

R["avg_year_range"] = [min(avg_year.values()), max(avg_year.values())]
json.dump(R, open("data/network_results.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps({k: R[k] for k in ["keyword_map", "keyword_partition", "avg_year_range", "country_network"]}, indent=1, ensure_ascii=False, default=str))
