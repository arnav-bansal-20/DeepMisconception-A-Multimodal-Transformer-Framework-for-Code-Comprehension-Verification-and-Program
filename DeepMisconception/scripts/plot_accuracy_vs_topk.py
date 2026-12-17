#!/usr/bin/env python3
"""Evaluate and plot Accuracy & Macro-F1 vs. Top-K Ranked Coding-Process Features.

Uses the frozen trained CombinedProcessTransformer and NumericalProcessBaseline on
the held-out test split (N=627) without retraining or modifying weights.
For each K in 1..24, the Top-K features (ordered by results/feature_importance_24.csv)
retain their standardized test values while the remaining 24-K features are set to
0.0 (their training-split mean). Also compares against 20 random orderings (mean +/- SD).
"""

import json
import os
import sys
from pathlib import Path

os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "process_transformer_results/scripts"))

from process_model_and_dataset import (
    EXACT_24_FEATURES,
    CombinedProcessTransformer,
    NumericalProcessBaseline,
    ProcessDataset,
)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "font.size": 10,
    "axes.labelsize": 10.5,
    "axes.titlesize": 11.5,
    "xtick.labelsize": 9.0,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 8.5,
    "figure.titlesize": 13.5,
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

RANK_CSV = ROOT / "results/feature_importance_24.csv"
OUT_CSV = ROOT / "results/accuracy_vs_topk_24.csv"
OUT_PNG = ROOT / "results/figures/process_accuracy_vs_topk.png"
OUT_PDF = ROOT / "results/figures/process_accuracy_vs_topk.pdf"


@torch.no_grad()
def eval_subset(model, event_ids, time_features, mask, num_feats, labels, active_indices, is_combined=True):
    masked = torch.zeros_like(num_feats)
    if active_indices:
        masked[:, active_indices] = num_feats[:, active_indices]
    if is_combined:
        logits = model(event_ids, time_features, mask, masked)["logits"]
    else:
        logits = model(masked)["logits"]
    preds = logits.argmax(dim=-1).cpu().numpy()
    acc = float(accuracy_score(labels, preds)) * 100.0
    f1 = float(f1_score(labels, preds, average="macro")) * 100.0
    return acc, f1


def main() -> None:
    device = torch.device("cpu")
    rank_df = pd.read_csv(RANK_CSV).sort_values("rank")
    ranked_features = rank_df["feature"].tolist()
    feat_to_idx = {f: i for i, f in enumerate(EXACT_24_FEATURES)}
    ranked_indices = [feat_to_idx[f] for f in ranked_features]

    norm_stats = json.loads((ROOT / "process_transformer_results/checkpoints/normalization_stats.json").read_text())
    vocab = json.loads((ROOT / "process_transformer_results/checkpoints/event_vocab.json").read_text())

    test_ds = ProcessDataset(
        partition="test",
        dataset_dir=str(ROOT / "DeepMisconception_Corrected_Dataset"),
        max_seq_len=32,
        norm_stats=norm_stats,
        vocab=vocab,
        filter_sufficient_evidence=True,
    )
    event_ids = torch.stack([test_ds[i]["event_ids"] for i in range(len(test_ds))]).to(device)
    time_features = torch.stack([test_ds[i]["time_features"] for i in range(len(test_ds))]).to(device)
    mask = torch.stack([test_ds[i]["mask"] for i in range(len(test_ds))]).to(device)
    num_feats = torch.stack([test_ds[i]["num_features"] for i in range(len(test_ds))]).to(device)
    labels = np.array(test_ds.labels)

    comb_model = CombinedProcessTransformer(vocab_size=len(vocab), in_features=24, d_model=64, num_classes=3).to(device)
    comb_ckpt = torch.load(ROOT / "process_transformer_results/checkpoints/combined_process_transformer_best.pt", map_location=device, weights_only=False)
    comb_model.load_state_dict(comb_ckpt["model_state"])
    comb_model.eval()

    num_model = NumericalProcessBaseline(in_features=24, num_classes=3).to(device)
    num_ckpt = torch.load(ROOT / "process_transformer_results/checkpoints/numerical_baseline_best.pt", map_location=device, weights_only=False)
    num_model.load_state_dict(num_ckpt["model_state"])
    num_model.eval()

    rng = np.random.default_rng(42)
    n_rand = 20
    ks = list(range(1, 25))
    rows = []

    for k in ks:
        top_idx = ranked_indices[:k]
        c_acc, c_f1 = eval_subset(comb_model, event_ids, time_features, mask, num_feats, labels, top_idx, is_combined=True)
        n_acc, n_f1 = eval_subset(num_model, event_ids, time_features, mask, num_feats, labels, top_idx, is_combined=False)

        rc_accs, rn_accs = [], []
        for _ in range(n_rand):
            r_idx = rng.choice(24, size=k, replace=False).tolist()
            rc_a, _ = eval_subset(comb_model, event_ids, time_features, mask, num_feats, labels, r_idx, is_combined=True)
            rn_a, _ = eval_subset(num_model, event_ids, time_features, mask, num_feats, labels, r_idx, is_combined=False)
            rc_accs.append(rc_a)
            rn_accs.append(rn_a)

        rows.append({
            "k": k,
            "added_feature": ranked_features[k - 1],
            "added_display_name": rank_df.iloc[k - 1]["display_name"],
            "proc_transformer_acc": c_acc,
            "proc_transformer_f1": c_f1,
            "proc_transformer_rand_acc_mean": float(np.mean(rc_accs)),
            "proc_transformer_rand_acc_std": float(np.std(rc_accs)),
            "num_branch_acc": n_acc,
            "num_branch_f1": n_f1,
            "num_branch_rand_acc_mean": float(np.mean(rn_accs)),
            "num_branch_rand_acc_std": float(np.std(rn_accs)),
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_CSV, index=False)
    print(f"[OK] Saved {OUT_CSV}")

    # Plot 1x2 figure: (a) CombinedProcessTransformer, (b) NumericalProcessBaseline (K = 2 to 10)
    plot_df = out_df[(out_df["k"] >= 2) & (out_df["k"] <= 10)].copy()

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.0), sharey=True)
    fig.suptitle(
        "Accuracy & Macro-F1 vs. Top-K Ranked Coding-Process Features (K = 2 to 10)",
        fontweight="bold",
        y=0.99,
    )

    panels = [
        (
            axes[0],
            "(a) Combined Process Transformer (Events + Top-K Features)",
            "proc_transformer_acc",
            "proc_transformer_f1",
            "proc_transformer_rand_acc_mean",
            "proc_transformer_rand_acc_std",
        ),
        (
            axes[1],
            "(b) Numerical Process Branch (Top-K Features Only)",
            "num_branch_acc",
            "num_branch_f1",
            "num_branch_rand_acc_mean",
            "num_branch_rand_acc_std",
        ),
    ]

    for ax, title, acc_col, f1_col, rand_m, rand_s in panels:
        k_vals = plot_df["k"].values
        acc_vals = plot_df[acc_col].values
        f1_vals = plot_df[f1_col].values
        rm_vals = plot_df[rand_m].values
        rs_vals = plot_df[rand_s].values

        ax.plot(k_vals, acc_vals, marker="o", linewidth=2.3, markersize=5.5, color="#2563EB", label="Top-K Ranked Accuracy (%)")
        ax.plot(k_vals, f1_vals, marker="s", linewidth=2.1, markersize=5.0, color="#059669", label="Top-K Ranked Macro-F1 (%)")
        ax.plot(k_vals, rm_vals, linestyle="--", linewidth=1.7, color="#64748B", label="Random-K Accuracy (Mean ± SD)")
        ax.fill_between(k_vals, rm_vals - rs_vals, rm_vals + rs_vals, color="#94A3B8", alpha=0.22)

        k2_acc = float(plot_df.loc[plot_df["k"] == 2, acc_col].iloc[0])
        k10_acc = float(plot_df.loc[plot_df["k"] == 10, acc_col].iloc[0])
        ax.scatter([2, 10], [k2_acc, k10_acc], color="#DC2626", zorder=5, s=42)
        ax.annotate(
            f"K=2: {k2_acc:.1f}%",
            xy=(2, k2_acc),
            xytext=(2.15, k2_acc + 2.2),
            fontsize=8.5,
            fontweight="bold",
            color="#1E3A8A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#CBD5E1", alpha=0.92),
        )
        ax.annotate(
            f"K=10: {k10_acc:.1f}%",
            xy=(10, k10_acc),
            xytext=(8.45, k10_acc + 2.2),
            fontsize=8.5,
            fontweight="bold",
            color="#1E3A8A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#CBD5E1", alpha=0.92),
        )

        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Number of Top-Ranked Features Retained (K)", fontweight="bold")
        ax.set_xticks(list(range(2, 11)))
        ax.set_xlim(1.6, 10.4)
        ax.set_ylim(24, 65)
        ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1")

    axes[0].set_ylabel("Score (%)", fontweight="bold")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_PNG)
    fig.savefig(OUT_PDF)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PNG}")
    print(f"[OK] Saved {OUT_PDF}")


if __name__ == "__main__":
    main()
