#!/usr/bin/env python3
"""Polish dataset and ablation figures in results/figures/ for paper publication.

Improves readability, removes raw snake_case variable names, adds annotated
correlation values, integer axis ticks, sample counts, and non-overlapping
text backgrounds without altering any underlying data or model results.
"""

import os
from pathlib import Path

os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "font.size": 10,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "figure.titlesize": 13,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
})

ROOT = Path(__file__).resolve().parents[2]
RESULTS_FIG_DIR = ROOT / "results" / "figures"
RESULTS_FIG_DIR.mkdir(parents=True, exist_ok=True)


def polish_code_diversity() -> None:
    df = pd.read_csv(ROOT / "DeepMisconception_Corrected_Dataset/data/integrated/multimodal_sessions.csv")
    counts = df["code_correctness_status"].value_counts()
    order = ["correct", "partially_correct", "incorrect"]
    labels = ["Correct", "Partially Correct", "Incorrect"]
    colors = ["#16A34A", "#F59E0B", "#DC2626"]
    values = [int(counts.get(k, 0)) for k in order]
    total = sum(values)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    wedges, texts, autotexts = ax.pie(
        values,
        labels=[f"{lbl}\n(n = {val:,})" for lbl, val in zip(labels, values)],
        autopct=lambda pct: f"{pct:.1f}%",
        startangle=140,
        colors=colors,
        pctdistance=0.62,
        wedgeprops=dict(edgecolor="white", linewidth=1.8),
        textprops=dict(fontsize=10.5, fontweight="bold", color="#1E293B"),
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(11)
        at.set_fontweight("bold")

    ax.set_title(f"Code Correctness Distribution Across Sessions (N = {total:,})",
                 fontweight="bold", fontsize=12.5, pad=14)
    plt.tight_layout()
    out = RESULTS_FIG_DIR / "code_diversity.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"[OK] Saved {out}")


def polish_feature_correlations() -> None:
    df = pd.read_csv(ROOT / "DeepMisconception_Corrected_Dataset/data/process/process_features_24.csv")
    cols = [
        "n_events",
        "duration_s",
        "typed_chars",
        "paste_chars",
        "n_runs",
        "n_errors",
        "n_tests",
        "n_test_pass",
        "final_state_pass",
    ]
    pretty = [
        "Total Events",
        "Duration (s)",
        "Typed Chars",
        "Pasted Chars",
        "Exec Runs",
        "Total Errors",
        "Test Runs",
        "Passed Tests",
        "Final Pass",
    ]
    corr = df[cols].corr().values

    fig, ax = plt.subplots(figsize=(9.0, 7.6))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1.0, vmax=1.0, aspect="auto")
    ax.grid(False)

    ax.set_xticks(np.arange(len(pretty)))
    ax.set_yticks(np.arange(len(pretty)))
    ax.set_xticklabels(pretty, rotation=35, ha="right", fontweight="bold", fontsize=9.5)
    ax.set_yticklabels(pretty, fontweight="bold", fontsize=9.5)

    for i in range(len(pretty)):
        for j in range(len(pretty)):
            val = corr[i, j]
            txt_color = "white" if abs(val) > 0.55 else "#0F172A"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    fontsize=8.5, fontweight="bold", color=txt_color)

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Pearson Correlation (r)", fontweight="bold", fontsize=10.5)
    ax.set_title("Key Coding-Process Feature Correlation Matrix (N = 5,000)",
                 fontweight="bold", fontsize=12.5, pad=16)

    plt.tight_layout()
    out = RESULTS_FIG_DIR / "feature_correlations.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"[OK] Saved {out}")


def polish_feature_distributions() -> None:
    df = pd.read_csv(ROOT / "DeepMisconception_Corrected_Dataset/data/process/process_features_24.csv")

    fig, axes = plt.subplots(2, 2, figsize=(11.2, 8.2))
    fig.suptitle("Coding-Process Behavioural Feature Distributions (N = 5,000)",
                 fontweight="bold", fontsize=13.5, y=0.98)

    # 1. Session Duration
    ax = axes[0, 0]
    ax.hist(df["duration_s"], bins=30, color="#0284C7", edgecolor="#0F172A", linewidth=0.7, zorder=3)
    ax.set_title("Session Duration Distribution (s)", fontweight="bold")
    ax.set_xlabel("Duration (seconds)", fontweight="bold")
    ax.set_ylabel("Session Count", fontweight="bold")

    # 2. Process Event Count (discrete integers)
    ax = axes[0, 1]
    ev_counts = df["n_events"].value_counts().sort_index()
    ax.bar(ev_counts.index, ev_counts.values, width=0.55, color="#93C5FD", edgecolor="#0F172A", linewidth=0.8, zorder=3)
    ax.set_xticks(ev_counts.index)
    ax.set_title("Process Event Count per Session", fontweight="bold")
    ax.set_xlabel("Total Process Events", fontweight="bold")
    ax.set_ylabel("Session Count", fontweight="bold")

    # 3. Encountered Errors (discrete 0 / 1)
    ax = axes[1, 0]
    err_counts = df["n_errors"].value_counts().sort_index()
    ax.bar(err_counts.index, err_counts.values, width=0.4, color="#EC4899", edgecolor="#0F172A", linewidth=0.8, zorder=3)
    ax.set_xticks(err_counts.index)
    ax.set_xticklabels([f"{int(k)}" for k in err_counts.index])
    ax.set_title("Encountered Errors per Session", fontweight="bold")
    ax.set_xlabel("Error Count", fontweight="bold")
    ax.set_ylabel("Session Count", fontweight="bold")

    # 4. Passed Test Cases (discrete integers)
    ax = axes[1, 1]
    test_counts = df["n_test_pass"].value_counts().sort_index()
    ax.bar(test_counts.index, test_counts.values, width=0.45, color="#16A34A", edgecolor="#0F172A", linewidth=0.8, zorder=3)
    ax.set_xticks(test_counts.index)
    ax.set_xticklabels([f"{int(k)}" for k in test_counts.index])
    ax.set_title("Passing Test Cases per Session", fontweight="bold")
    ax.set_xlabel("Passed Test Cases", fontweight="bold")
    ax.set_ylabel("Session Count", fontweight="bold")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out = RESULTS_FIG_DIR / "feature_distributions.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"[OK] Saved {out}")


def polish_multimodal_ablation() -> None:
    variants = [
        "Complete Multimodal Architecture",
        "Without Code Modality",
        "Without Viva Modality",
        "Without Process Modality",
        "Without Numerical Process Features",
        "Without Cross-Modal Alignment",
    ]
    accuracy = [0.9075, 0.9027, 0.9123, 0.9059, 0.9043, 0.6651]
    macro_f1 = [0.8850, 0.8650, 0.8931, 0.8861, 0.8689, 0.2655]
    deltas = [0.0000, -0.0200, +0.0081, +0.0011, -0.0161, -0.6195]

    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    y = np.arange(len(variants))
    height = 0.34

    ax.axhspan(-0.45, 0.45, color="#EFF6FF", alpha=0.8, zorder=0)
    ax.barh(y + height / 2, accuracy, height, label="Accuracy", color="#2563EB", edgecolor="#1E293B", linewidth=0.8, zorder=3)
    colors_f1 = ["#059669" if d >= -0.1 else "#DC2626" for d in deltas]
    ax.barh(y - height / 2, macro_f1, height, label="Macro-F1", color=colors_f1, edgecolor="#064E3B", linewidth=0.8, zorder=3)

    ax.set_yticks(y)
    ax.set_yticklabels(variants, fontweight="bold", fontsize=10.5)
    ax.set_xlabel("Metric Score on Held-Out Test Set (N=627)", fontweight="bold", labelpad=8)
    ax.set_xlim(0.0, 1.18)
    ax.axvline(0.333, color="#94A3B8", linestyle=":", linewidth=1.2, label="Chance Level (0.333)", zorder=2)

    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=True,
              facecolor="#F8FAFC", edgecolor="#CBD5E1", fontsize=9.5)
    ax.set_title("Systematic Modality & Component Ablation Analysis",
                 fontweight="bold", pad=32, fontsize=12.5)

    for i in range(len(variants)):
        ax.text(
            accuracy[i] + 0.012, y[i] + height / 2, f"{accuracy[i]:.3f}",
            va="center", ha="left", fontsize=8.5, fontweight="bold", color="#1E3A8A",
            zorder=5, bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none", alpha=0.85),
        )
        delta_str = f" ({deltas[i]:+.3f})" if i > 0 else " (Ref)"
        ax.text(
            macro_f1[i] + 0.012, y[i] - height / 2, f"{macro_f1[i]:.3f}{delta_str}",
            va="center", ha="left", fontsize=8.5, fontweight="bold",
            color="#DC2626" if deltas[i] < -0.1 else "#064E3B",
            zorder=5, bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none", alpha=0.85),
        )

    plt.tight_layout()
    out = RESULTS_FIG_DIR / "multimodal_ablation_comparison.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"[OK] Saved {out}")


def main() -> None:
    polish_code_diversity()
    polish_feature_correlations()
    polish_feature_distributions()
    polish_multimodal_ablation()


if __name__ == "__main__":
    main()
