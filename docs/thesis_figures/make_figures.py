"""
docs/thesis_figures/make_figures.py
===================================
Thesis figures (300 dpi PNG, Times New Roman) from the project's committed results.

Numbers come from evaluation/results/compare/*.json at the commits named below, from
evaluation/results/{tfidf_lr_baseline,inlegalbert}_47class.json and from data/eval/kanoon_gold.csv.
The pipeline diagram is cropped from paper/main_springer.pdf.

Run:  python docs/thesis_figures/make_figures.py
"""
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight"})
DARK, MID, LIGHT, RED = "#1E2761", "#5B6BB5", "#B9C2E8", "#B42330"


def bars(ax, labels, series, colours, fmt="{:.0f}%"):
    n, width = len(series), 0.8 / len(series)
    for i, (name, vals) in enumerate(series.items()):
        xs = [x + (i - (n - 1) / 2) * width for x in range(len(labels))]
        b = ax.bar(xs, vals, width, label=name, color=colours[i], edgecolor="black", linewidth=0.4)
        ax.bar_label(b, labels=[fmt.format(v) for v in vals], fontsize=9, padding=2)
    ax.set_xticks(range(len(labels)), labels)


def save(fig, name):
    fig.savefig(HERE / name)
    plt.close(fig)
    print("wrote", name)


# 1. Retrieval on the court-ruled set (29 in-scope + mixed rows); commits 3c0767e, f3b46fd, d13deed, 592ef26
fig, ax = plt.subplots(figsize=(6.3, 3.4))
stages = ["Baseline", "+ Bug fixes", "+ Keyword rules", "+ Map ranked first"]
bars(ax, stages, {"Hit@1": [31, 34, 38, 76], "Hit@3": [52, 62, 76, 93], "Hit@5": [55, 76, 97, 97]}, [DARK, MID, LIGHT])
ax.set_ylabel("Clauses (%)"); ax.set_ylim(0, 108)
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.14))
save(fig, "fig_retrieval_progression.png")

# 2. v1 template vs v2 verified LLM on the 36 court-ruled clauses (commit 592ef26)
fig, ax = plt.subplots(figsize=(6.3, 3.4))
metrics = ["Citation precision\nvs court", "Out-of-scope\nrefused (of 7)", "In-scope wrongly\nrefused (of 25)", "Clauses\nanswered (of 36)"]
bars(ax, metrics, {"v1 template": [22, 0, 0, 100], "v2 verified LLM": [69, 43, 28, 67]}, [LIGHT, DARK])
ax.set_ylabel("%"); ax.set_ylim(0, 115); ax.legend(frameon=False, loc="upper left")
save(fig, "fig_v1_vs_v2.png")

# 3. v2 development (commits f2d7435, 3c0767e, e521db7, 592ef26)
fig, ax = plt.subplots(figsize=(6.3, 3.4))
steps = ["Initial", "Reasoning off", "Long quotes kept", "Retrieval fixes"]
bars(ax, steps, {"Clauses answered (%)": [11, 31, 61, 67], "In-scope wrongly refused (%)": [92, 72, 40, 28]}, [DARK, RED])
ax.set_ylabel("%"); ax.set_ylim(0, 110); ax.legend(frameon=False, loc="upper right")
save(fig, "fig_v2_development.png")

# 4. Classifiers on the fixed 47-class held-out split (1,940 clauses)
rep = {k: json.loads((ROOT / f"evaluation/results/{k}_47class.json").read_text(encoding="utf-8"))
       for k in ("tfidf_lr_baseline", "inlegalbert")}
print("classifier result keys:", {k: list(v)[:6] for k, v in rep.items()})
fig, ax = plt.subplots(figsize=(6.3, 3.2))
bars(ax, ["Accuracy", "Weighted F1", "Macro F1"],
     {"TF-IDF + LR": [82.5, 82.4, 74.0], "InLegalBERT (fine-tuned)": [85.6, 84.7, 70.8]}, [LIGHT, DARK], fmt="{:.1f}")
ax.set_ylabel("Score (x100)"); ax.set_ylim(0, 105); ax.legend(frameon=False, loc="lower right")
save(fig, "fig_classifier_comparison.png")

# 5. Court-ruled gold set composition
rows = list(csv.DictReader(open(ROOT / "data/eval/kanoon_gold.csv", encoding="utf-8-sig")))
courts = Counter("Supreme Court" if r["court"] == "SC" else "High Courts" for r in rows)
outcome = Counter(r["outcome"].replace("_", " ") for r in rows)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.8))
a1.bar(list(courts), list(courts.values()), color=[DARK, MID], edgecolor="black", linewidth=0.4)
a1.bar_label(a1.containers[0], fontsize=9); a1.set_title("Source court", fontsize=11); a1.set_ylabel("Clauses")
order = ["enforceable", "unenforceable", "partly enforceable"]
a2.bar(["Enforced", "Not\nenforced", "Partly enforced\n(read down)"], [outcome[o] for o in order],
       color=[DARK, RED, MID], edgecolor="black", linewidth=0.4)
a2.bar_label(a2.containers[0], fontsize=9); a2.set_title("Court outcome", fontsize=11)
a2.tick_params(axis="x", labelsize=9)
save(fig, "fig_gold_set.png")
assert sum(courts.values()) == 36 and sum(outcome[o] for o in order) == 36

# 6. Pipeline diagram, cropped from the Springer paper (page with Fig. 1)
import pymupdf

doc = pymupdf.open(ROOT / "paper/main_springer.pdf")
for page in doc:
    if "Fig. 1." in page.get_text():
        rects = [d["rect"] for d in page.get_drawings()]
        box = rects[0]
        for r in rects[1:]:
            box |= r
        page.get_pixmap(dpi=300, clip=box + (-6, -6, 6, 6)).save(str(HERE / "fig_pipeline.png"))
        print("wrote fig_pipeline.png")
        break
