"""Figures for the README, in the project colours."""

from __future__ import annotations

from pathlib import Path

from .run import by_k

BLUE, YELLOW, RED, GREEN = "#1f4e9c", "#e8b100", "#c8102e", "#7bc96f"


def figures(res: dict, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.mkdir(parents=True, exist_ok=True)
    M = res["models"]
    colours = {"describe": YELLOW, "supervised": BLUE, "word_char": GREEN, "context": RED}

    # 1. Recall against reading budget.
    fig, ax = plt.subplots(figsize=(6, 4))
    for n, m in M.items():
        xs = [v["reading"] * 100 for v in m["by_k"].values()]
        ys = [v["recall"] for v in m["by_k"].values()]
        ax.plot(xs, ys, marker="o", lw=2, color=colours.get(n, "#555555"), label=n)
    ax.set_xlabel("share of the contract read (%)")
    ax.set_ylabel("clauses caught (recall)")
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "recall_vs_reading.png", dpi=160)
    plt.close(fig)

    # 2. Learning curve.
    lc = res.get("learning_curve", {})
    if lc:
        ns = [int(k) for k in lc]
        fig, ax = plt.subplots(figsize=(5.4, 3.6))
        mean = [lc[str(n)]["mean_recall@3"] for n in ns]
        lo = [lc[str(n)]["min_recall@3"] for n in ns]
        hi = [lc[str(n)]["max_recall@3"] for n in ns]
        ax.fill_between(ns, lo, hi, color=BLUE, alpha=0.18, lw=0)
        ax.plot(ns, mean, marker="o", lw=2, color=BLUE, label="context scorer (range over 3 samples)")
        d = by_k(M["describe"], 3)["recall"]
        ax.axhline(d, color=YELLOW, lw=2, ls="--", label="zero-shot describe (no labels)")
        ax.set_xscale("log")
        ax.set_xticks(ns, [str(n) for n in ns])
        ax.minorticks_off()
        ax.set_xlabel("annotated training contracts")
        ax.set_ylabel("recall at 3 sentences per category")
        ax.set_ylim(0, 1)
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(out / "learning_curve.png", dpi=160)
        plt.close(fig)

    # 3. Per-category hit@3 for the best scorer against describe.
    best = max(M, key=lambda n: by_k(M[n], 3)["recall"])
    pc = M[best]["per_category"]
    cats = [c for c in sorted(pc, key=lambda c: pc[c]["hit@3"]) if pc[c]["n_with"] >= 5]
    fig, ax = plt.subplots(figsize=(7, 0.22 * len(cats) + 1))
    y = range(len(cats))
    ax.barh(y, [pc[c]["hit@3"] for c in cats], color=BLUE, label=best)
    ax.scatter(
        [M["describe"]["per_category"][c]["hit@3"] for c in cats], y, color=YELLOW, zorder=3, s=18, label="describe"
    )
    ax.set_yticks(list(y), cats, fontsize=7)
    ax.set_xlabel("hit@3 (contracts with the clause)")
    ax.set_xlim(0, 1.02)
    ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "per_category.png", dpi=160)
    plt.close(fig)
