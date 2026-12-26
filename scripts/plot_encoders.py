"""Recall against reading budget: the sparse context scorer and plain word model against two frozen dense encoders."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

root = Path(__file__).resolve().parent.parent
sparse = json.loads((root / "results" / "summary.json").read_text())["models"]
dense = json.loads((root / "results" / "encoder_summary.json").read_text())
series = [
    ("context (TF-IDF + neighbours)", sparse["context"]["by_k"], "#1f5fbf"),
    ("supervised (TF-IDF)", sparse["supervised"]["by_k"], "#7fcf7f"),
    ("Legal-BERT, frozen", dense["nlpaueb/legal-bert-base-uncased"]["by_k"], "#f2c200"),
    ("BGE-base, frozen", dense["BAAI/bge-base-en-v1.5"]["by_k"], "#d62828"),
]
fig, ax = plt.subplots(figsize=(7, 4.3))
for label, by_k, c in series:
    ks = sorted(by_k, key=int)
    ax.plot(
        [100 * by_k[k]["reading"] for k in ks],
        [100 * by_k[k]["recall"] for k in ks],
        "-o",
        color=c,
        lw=2,
        ms=5,
        label=label,
    )
ax.set_xlabel("Share of the contract read (%)")
ax.set_ylabel("Annotated clauses found (%)")
ax.set_ylim(65, 100)
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.grid(color="#ddd", lw=0.6)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
plt.tight_layout()
plt.savefig(root / "figures" / "encoders_vs_sparse.png", dpi=160)
