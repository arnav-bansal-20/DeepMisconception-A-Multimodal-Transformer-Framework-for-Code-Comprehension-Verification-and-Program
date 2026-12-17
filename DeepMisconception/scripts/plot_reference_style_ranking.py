#!/usr/bin/env python3
"""Generate reference-style vertical descending feature-ranking figure with
category-grouped inset and Top-10 breakdown from results/feature_importance_24.csv.
"""

import os
from pathlib import Path

os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib"
import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "Georgia"],
    "font.size": 10,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 9.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.edgecolor": "#1E293B",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
})

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "results/feature_importance_24.csv"
OUT_PNG = ROOT / "results/figures/process_feature_ranking_grouped.png"
OUT_PDF = ROOT / "results/figures/process_feature_ranking_grouped.pdf"

CAT_ORDER = [
    "Final State",
    "Editing Activity",
    "Debugging & Testing",
    "Execution",
    "Temporal Behaviour",
    "Event Volume",
]

CAT_COLORS = {
    "Final State": "#C2410C",          # burnt orange / brown-red
    "Editing Activity": "#1D4ED8",     # royal blue
    "Debugging & Testing": "#059669",  # emerald green
    "Execution": "#D97706",            # amber
    "Temporal Behaviour": "#7C3AED",   # violet
    "Event Volume": "#0284C7",         # sky blue
}


def main() -> None:
    df = pd.read_csv(CSV_PATH).sort_values("rank").reset_index(drop=True)

    scores = df["proc_transformer_delta_f1_mean"].values
    stds = df["proc_transformer_delta_f1_std"].values
    names = df["display_name"].values
    cats = df["category"].values
    colors = [CAT_COLORS[c] for c in cats]

    fig, ax = plt.subplots(figsize=(13.2, 7.6))

    x = np.arange(len(df))
    ax.bar(
        x,
        scores,
        width=0.72,
        color=colors,
        edgecolor="#0F172A",
        linewidth=0.7,
        zorder=3,
    )
    ax.axhline(0.0, color="#334155", linewidth=0.8, zorder=2)
    ax.grid(axis="y", linestyle="--", alpha=0.25, zorder=0)

    # Top-10 blue dashed rectangle on main chart
    top_k = 10
    top_max = float(np.max(scores[:top_k]))
    rect_main = mpatches.Rectangle(
        (-0.48, -0.002),
        top_k - 0.04,
        top_max + 0.007,
        fill=False,
        edgecolor="#1D4ED8",
        linestyle="--",
        linewidth=2.0,
        zorder=5,
    )
    ax.add_patch(rect_main)
    ax.text(
        (top_k - 1) / 2.0,
        top_max + 0.0075,
        "Top 10 Relevant Features",
        ha="center",
        va="bottom",
        fontsize=10.5,
        fontweight="bold",
        color="#1D4ED8",
        zorder=6,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=90, ha="center", va="top", fontsize=8.8, fontweight="bold")
    ax.set_xlim(-0.8, len(df) - 0.2)
    ax.set_ylim(-0.004, 0.135)
    ax.set_xlabel("Coding-Process Feature Ranking (Rank 1 to 24)", fontweight="bold", labelpad=8)
    ax.set_ylabel("Permutation Importance (Δ Macro-F1)", fontweight="bold", labelpad=8)
    ax.set_title(
        "Coding-Process Feature Ranking & Category-Grouped Relevance",
        fontweight="bold",
        fontsize=13,
        pad=14,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # -------------------------------------------------------------------------
    # Inset in upper-right: Bars grouped by behavioural category + Top-10 boxes
    # -------------------------------------------------------------------------
    ax_in = ax.inset_axes([0.46, 0.44, 0.52, 0.51])
    ax_in.set_facecolor("#FFFFFF")

    cursor = 0
    group_centers = []
    top10_counts = {}
    for cat in CAT_ORDER:
        sub = df[df["category"] == cat].sort_values("rank")
        sub_scores = sub["proc_transformer_delta_f1_mean"].values
        sub_ranks = sub["rank"].values
        n_sub = len(sub)
        xs = np.arange(cursor, cursor + n_sub)
        ax_in.bar(
            xs,
            sub_scores,
            width=0.76,
            color=CAT_COLORS[cat],
            edgecolor="#0F172A",
            linewidth=0.55,
            zorder=3,
        )
        n_top = int(np.sum(sub_ranks <= top_k))
        top10_counts[cat] = n_top
        if n_top > 0:
            grp_max = float(np.max(sub_scores[:n_top]))
            box = mpatches.Rectangle(
                (cursor - 0.44, -0.001),
                n_top - 0.12,
                grp_max + 0.006,
                fill=False,
                edgecolor="#1D4ED8",
                linestyle=":",
                linewidth=1.5,
                zorder=5,
            )
            ax_in.add_patch(box)

        group_centers.append((cursor + (n_sub - 1) / 2.0, cat))
        cursor += n_sub + 0.8  # small gap between category groups

    ax_in.axhline(0.0, color="#334155", linewidth=0.7, zorder=2)
    ax_in.grid(axis="y", linestyle="--", alpha=0.25, zorder=0)
    ax_in.set_xlim(-0.8, cursor - 0.2)
    ax_in.set_ylim(-0.003, 0.130)
    ax_in.set_xticks([c[0] for c in group_centers])
    ax_in.set_xticklabels(
        ["Final\nState", "Editing\nActivity", "Debug &\nTesting", "Execution", "Temporal\nBehav.", "Event\nVol."],
        fontsize=7.6,
        fontweight="bold",
    )
    ax_in.tick_params(axis="y", labelsize=8.0)
    ax_in.set_ylabel("Δ Macro-F1", fontsize=8.5, fontweight="bold")
    ax_in.set_title("Category-Grouped Feature Relevance (Dotted = in Top 10)", fontsize=9.2, fontweight="bold", pad=5)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)

    # -------------------------------------------------------------------------
    # Breakdown box directly below the inset (matching reference style)
    # -------------------------------------------------------------------------
    legend_handles = []
    for cat in CAT_ORDER:
        cnt = top10_counts[cat]
        pct = 100.0 * cnt / top_k
        lbl = f"{cat}: {cnt} attr. ({pct:.0f}%)"
        legend_handles.append(
            mpatches.Patch(facecolor=CAT_COLORS[cat], edgecolor="#0F172A", linewidth=0.6, label=lbl)
        )

    ax.legend(
        handles=legend_handles,
        title="Top 10 Relevant Features Breakdown",
        title_fontsize=9.2,
        fontsize=8.3,
        loc="lower right",
        bbox_to_anchor=(0.985, 0.13),
        ncol=2,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#94A3B8",
        columnspacing=1.0,
        handlelength=1.4,
    )

    plt.tight_layout()
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG)
    fig.savefig(OUT_PDF)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PNG}")
    print(f"[OK] Saved {OUT_PDF}")


if __name__ == "__main__":
    main()
