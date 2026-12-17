#!/usr/bin/env python3
"""Generate publication-quality Training & Validation curves from saved training logs."""

import json
import os
from pathlib import Path

os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "font.size": 10,
    "axes.labelsize": 10.5,
    "axes.titlesize": 11.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 8.8,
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

ROOT = Path(__file__).resolve().parents[2]
MM_LOG = ROOT / "DeepMisconception/logs/multimodal_training_history.json"
PROC_LOG = ROOT / "process_transformer_results/logs/combined_training_history.json"
OUT_PNG = ROOT / "results/figures/training_validation_curves.png"
OUT_PDF = ROOT / "results/figures/training_validation_curves.pdf"


def main() -> None:
    mm = json.loads(MM_LOG.read_text())
    proc = json.loads(PROC_LOG.read_text())

    mm_hist = mm["history"]
    mm_ep = [h["epoch"] for h in mm_hist]
    mm_tr_loss = [h["train_loss"] for h in mm_hist]
    mm_va_loss = [h["val_loss"] for h in mm_hist]
    mm_va_acc = [h["val_acc"] * 100.0 for h in mm_hist]
    mm_va_f1 = [h["val_macro_f1"] * 100.0 for h in mm_hist]
    mm_best = int(mm["best_epoch"])

    pr_hist = proc["history"]
    pr_ep = [h["epoch"] for h in pr_hist]
    pr_tr_loss = [h["train_loss"] for h in pr_hist]
    pr_va_loss = [h["val_loss"] for h in pr_hist]
    pr_tr_acc = [h["train_acc"] * 100.0 for h in pr_hist]
    pr_va_acc = [h["val_acc"] * 100.0 for h in pr_hist]
    pr_tr_f1 = [h["train_macro_f1"] * 100.0 for h in pr_hist]
    pr_va_f1 = [h["val_macro_f1"] * 100.0 for h in pr_hist]
    pr_best = int(proc["best_epoch"])

    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6))
    fig.suptitle(
        "Training & Validation Learning Curves (Checkpointing by Best Validation Loss)",
        fontweight="bold",
        y=0.98,
    )

    # (a) Multimodal Fusion Transformer - Loss
    ax = axes[0, 0]
    ax.plot(mm_ep, mm_tr_loss, marker="o", linewidth=2.0, markersize=4.5, color="#2563EB", label="Train Loss")
    ax.plot(mm_ep, mm_va_loss, marker="s", linewidth=2.0, markersize=4.5, color="#DC2626", label="Validation Loss")
    ax.axvline(mm_best, color="#059669", linestyle="--", linewidth=1.5, label=f"Best Checkpoint (Epoch {mm_best})")
    ax.set_title("(a) Multimodal Fusion Transformer — Loss", fontweight="bold")
    ax.set_xlabel("Epoch", fontweight="bold")
    ax.set_ylabel("Cross-Entropy Loss", fontweight="bold")
    ax.set_xticks(mm_ep)
    ax.legend(loc="upper right", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1")

    # (b) Multimodal Fusion Transformer - Validation Accuracy & Macro-F1
    ax = axes[0, 1]
    ax.plot(mm_ep, mm_va_acc, marker="o", linewidth=2.0, markersize=4.5, color="#2563EB", label="Validation Accuracy")
    ax.plot(mm_ep, mm_va_f1, marker="s", linewidth=2.0, markersize=4.5, color="#7C3AED", label="Validation Macro-F1")
    ax.axvline(mm_best, color="#059669", linestyle="--", linewidth=1.5, label=f"Best Checkpoint (Epoch {mm_best})")
    ax.set_title("(b) Multimodal Fusion Transformer — Validation Metrics", fontweight="bold")
    ax.set_xlabel("Epoch", fontweight="bold")
    ax.set_ylabel("Score (%)", fontweight="bold")
    ax.set_xticks(mm_ep)
    ax.set_ylim(92.0, 101.2)
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1")

    # (c) Combined Process Transformer - Loss
    ax = axes[1, 0]
    ax.plot(pr_ep, pr_tr_loss, marker="o", linewidth=2.0, markersize=4.5, color="#2563EB", label="Train Loss")
    ax.plot(pr_ep, pr_va_loss, marker="s", linewidth=2.0, markersize=4.5, color="#DC2626", label="Validation Loss")
    ax.axvline(pr_best, color="#059669", linestyle="--", linewidth=1.5, label=f"Best Checkpoint (Epoch {pr_best})")
    ax.set_title("(c) Combined Process Transformer — Loss", fontweight="bold")
    ax.set_xlabel("Epoch", fontweight="bold")
    ax.set_ylabel("Cross-Entropy Loss", fontweight="bold")
    ax.set_xticks(pr_ep)
    ax.legend(loc="center right", frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1")

    # (d) Combined Process Transformer - Train vs Val Accuracy & Macro-F1
    ax = axes[1, 1]
    ax.plot(pr_ep, pr_tr_acc, marker="o", linestyle="-", linewidth=1.8, markersize=4.0, color="#2563EB", label="Train Accuracy")
    ax.plot(pr_ep, pr_va_acc, marker="s", linestyle="--", linewidth=1.8, markersize=4.0, color="#0284C7", label="Validation Accuracy")
    ax.plot(pr_ep, pr_tr_f1, marker="^", linestyle="-", linewidth=1.8, markersize=4.0, color="#7C3AED", label="Train Macro-F1")
    ax.plot(pr_ep, pr_va_f1, marker="d", linestyle="--", linewidth=1.8, markersize=4.0, color="#D97706", label="Validation Macro-F1")
    ax.axvline(pr_best, color="#059669", linestyle=":", linewidth=1.6, label=f"Best Checkpoint (Epoch {pr_best})")
    ax.set_title("(d) Combined Process Transformer — Accuracy & Macro-F1", fontweight="bold")
    ax.set_xlabel("Epoch", fontweight="bold")
    ax.set_ylabel("Score (%)", fontweight="bold")
    ax.set_xticks(pr_ep)
    ax.set_ylim(30.0, 68.0)
    ax.legend(loc="lower right", ncol=2, frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1", fontsize=8.0)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG)
    fig.savefig(OUT_PDF)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PNG}")
    print(f"[OK] Saved {OUT_PDF}")


if __name__ == "__main__":
    main()
