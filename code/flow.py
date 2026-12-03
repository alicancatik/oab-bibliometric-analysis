"""Figure 1: record flow diagram (BIBLIO item 13 / PRISMA-S)."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

F = json.load(open("data/flow.json"))
INK, MUTED, LINE, FILL, SIDE = "#1f1f1d", "#5c5c57", "#8a8a85", "#eef4fc", "#f6f5f2"
fmt = lambda n: f"{n:,}"

fig, ax = plt.subplots(figsize=(7.2, 7.4)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

def box(x, y, w, h, text, fill=FILL, bold_first=True, size=8.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fill, ec=LINE, lw=0.9))
    lines = text.split("\n")
    ax.text(x + w / 2, y + h / 2, "\n".join(lines), ha="center", va="center", fontsize=size, color=INK, linespacing=1.45)

def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.1, mutation_scale=11))

def stage(y, label):
    ax.text(1.5, y, label, rotation=90, ha="center", va="center", fontsize=8.5, color=MUTED, fontweight="bold")

# main column
mx, mw = 8, 50
box(mx, 86, mw, 10, f"Web of Science Core Collection\n(SCI-EXPANDED + SSCI; 31 October 2026)\nInitial 8-term search: n = {fmt(F['wos_8term'])}")
box(mx, 66, mw, 10, f"Final search (7 terms)\nn = {fmt(F['wos_7term'])}")
box(mx, 44, mw, 12, f"Records checked for duplicates\n(unique WoS accession number)\nn = {fmt(F['wos_7term'])}; duplicates = 0")
box(mx, 22, mw, 10, f"Records included in the analysis\nn = {fmt(F['analysis_set'])}\n(articles 6,720; reviews 1,232)")
box(mx, 3, 23.5, 10, f"Period 1\n2004–2022\nn = {fmt(F['period1'])}")
box(mx + 26.5, 3, 23.5, 10, f"Period 2\n2023–2025\nn = {fmt(F['period2'])}")
arrow(mx + mw / 2, 86, mx + mw / 2, 76.4); arrow(mx + mw / 2, 66, mx + mw / 2, 56.4)
arrow(mx + mw / 2, 44, mx + mw / 2, 32.4)
arrow(mx + mw / 2 - 6, 22, mx + 11.75, 13.4); arrow(mx + mw / 2 + 6, 22, mx + 26.5 + 11.75, 13.4)

# side exclusions
sx, sw = 64, 34
box(sx, 72, sw, 18, f"Term removed from the search:\n\"urge incontinence\"\nRecords retrieved only\nby this term: n = {fmt(F['urge_only_removed'])}\n(precision 45% in sample screening)", fill=SIDE, size=7.8)
box(sx, 29, sw, 18, f"Excluded: n = {F['excluded_PY2026'] + F['excluded_retracted']}\n• Final publication year 2026\n  (early access in 2025): n = {F['excluded_PY2026']}\n• Retracted publications: n = {F['excluded_retracted']}", fill=SIDE, size=7.8)
box(sx, 3, sw, 18, "Search precision sample\n(two authors, independent)\n• Random 200 records (full set)\n• 100 records retrieved only\n  by \"urge incontinence\"", fill=SIDE, size=7.8)
arrow(mx + mw / 2, 81, sx - 0.6, 81)
arrow(mx + mw / 2, 38, sx - 0.6, 38)
ax.plot([mx + mw + 0.6, sx - 0.6], [27, 15], color=LINE, lw=1.0, ls=(0, (3, 2)))
stage(91, "Identification"); stage(61, "Screening"); stage(27, "Included")
fig.savefig("out/fig/Figure1_flow.png", dpi=300, bbox_inches="tight"); print("ok")
