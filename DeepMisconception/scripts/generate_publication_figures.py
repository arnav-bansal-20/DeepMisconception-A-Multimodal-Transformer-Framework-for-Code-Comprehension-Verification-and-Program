#!/usr/bin/env python3
"""Generate publication-quality IEEE figures from the trained DeepMisconception Multimodal Fusion Transformer.

1. t-SNE Visualization of 64-D Fused Multimodal Representations on the held-out test set.
2. Permutation Feature Importance Ranking of the 24 numerical coding-process features
   on the held-out test set.

Strictly uses the existing trained checkpoint (complete_multimodal_model_best.pt) and
precomputed held-out test split (N=627 Sufficient Evidence sessions) without modifying
any model weights, architecture, or classification logic.
"""
import os
import sys
from pathlib import Path
import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.manifold import TSNE
from sklearn.metrics import f1_score, accuracy_score

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "DeepMisconception" / "scripts"
MODEL_DIR = REPO_ROOT / "DeepMisconception" / "models" / "complete_multimodal_model"
OUT_DIR = REPO_ROOT / "results" / "figures"

sys.path.insert(0, str(SCRIPTS_DIR))
from train_cross_modal_alignment import CrossModalAlignmentModule
from train_multimodal_pipeline import MultimodalFusionTransformer

CLASS_NAMES = ["Understood", "Partial Understanding", "Possible Misconception"]

EXACT_24_FEATURES = [
    "n_events", "duration_s", "n_insert", "n_edit", "n_delete", "n_paste",
    "typed_chars", "paste_chars", "paste_char_ratio", "largest_insert_share",
    "n_runs", "n_syntax_errors", "n_runtime_errors", "n_errors", "n_debug_actions",
    "n_tests", "n_test_pass", "n_revisions", "n_errors_resolved", "idle_total_s",
    "max_idle_s", "mean_gap_s", "time_to_first_run_s", "final_state_pass"
]

FEATURE_DISPLAY_NAMES = {
    "n_events": "Total Process Events",
    "duration_s": "Session Duration (s)",
    "n_insert": "Code Insert Events",
    "n_edit": "Manual Edit Events",
    "n_delete": "Delete / Backspace Events",
    "n_paste": "Clipboard Paste Events",
    "typed_chars": "Manually Typed Characters",
    "paste_chars": "Pasted Characters",
    "paste_char_ratio": "Paste Character Ratio",
    "largest_insert_share": "Largest Single-Insert Share",
    "n_runs": "Sandbox Execution Runs",
    "n_syntax_errors": "Syntax Error Count",
    "n_runtime_errors": "Runtime Error Count",
    "n_errors": "Total Error Count",
    "n_debug_actions": "Debugging Actions",
    "n_tests": "Test Execution Count",
    "n_test_pass": "Passed Test Runs",
    "n_revisions": "Code Revision Cycles",
    "n_errors_resolved": "Resolved Errors Count",
    "idle_total_s": "Total Idle Time (s)",
    "max_idle_s": "Maximum Idle Pause (s)",
    "mean_gap_s": "Mean Inter-Event Gap (s)",
    "time_to_first_run_s": "Time to First Run (s)",
    "final_state_pass": "Final Submission Pass Status",
}


def set_ieee_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "grid.alpha": 0.35,
    })


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    set_ieee_style()
    device = torch.device("cpu")

    # 1. Load held-out test split (grouped by scenario_family_id, Sufficient Evidence)
    feats_path = MODEL_DIR / "precomputed_multimodal_features.pt"
    ckpt_path = MODEL_DIR / "complete_multimodal_model_best.pt"
    if not feats_path.exists():
        raise FileNotFoundError(f"Missing precomputed features: {feats_path}")
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Missing trained checkpoint: {ckpt_path}")

    bundle = torch.load(feats_path, map_location=device, weights_only=False)["test"]
    mask = bundle["is_sufficient"]

    code_emb = bundle["code_embeddings"][mask].to(device)
    viva_emb = bundle["viva_embeddings"][mask].to(device)
    proc_emb = bundle["process_embeddings"][mask].to(device)
    num_feat = bundle["numerical_features"][mask].to(device)
    y_true = bundle["labels"][mask].cpu().numpy()

    n_samples = len(y_true)
    print(f"Loaded held-out test split (Sufficient Evidence): N={n_samples}")
    for idx, cname in enumerate(CLASS_NAMES):
        print(f"  - {cname}: {int((y_true == idx).sum())}")

    # 2. Load trained Alignment + Multimodal Fusion Transformer
    align_module = CrossModalAlignmentModule().to(device)
    fusion_model = MultimodalFusionTransformer().to(device)
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    fusion_model.load_state_dict(ckpt["model_state"])
    align_module.load_state_dict(ckpt["align_state"])
    align_module.eval()
    fusion_model.eval()

    # 3. Extract 64-D fused representations and baseline predictions
    with torch.no_grad():
        aligned_code, aligned_viva = align_module(code_emb, viva_emb)
        out = fusion_model(
            code_emb, viva_emb, proc_emb, num_feat,
            aligned_code=aligned_code, aligned_viva=aligned_viva,
        )
        fused_64d = out["fused_embedding"].cpu().numpy()
        base_preds = out["logits"].argmax(dim=-1).cpu().numpy()

    base_acc = accuracy_score(y_true, base_preds)
    base_f1 = f1_score(y_true, base_preds, average="macro")
    print(f"Baseline Held-Out Test Performance: Accuracy={base_acc:.4f}, Macro-F1={base_f1:.4f}")

    # =========================================================================
    # FIGURE 1: t-SNE Visualization of 64-D Fused Representations
    # =========================================================================
    tsne = TSNE(
        n_components=2,
        perplexity=30,
        max_iter=1000,
        init="pca",
        learning_rate="auto",
        random_state=42,
    )
    coords_2d = tsne.fit_transform(fused_64d)

    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    class_styles = [
        ("Understood", "#0072B2", "o", 24, 0.72),
        ("Partial Understanding", "#E69F00", "s", 28, 0.80),
        ("Possible Misconception", "#D55E00", "^", 34, 0.85),
    ]
    for cls_idx, (cname, color, marker, size, alpha) in enumerate(class_styles):
        idx_mask = y_true == cls_idx
        n_cls = int(idx_mask.sum())
        ax.scatter(
            coords_2d[idx_mask, 0],
            coords_2d[idx_mask, 1],
            c=color,
            marker=marker,
            s=size,
            alpha=alpha,
            edgecolors="white",
            linewidths=0.4,
            label=f"{cname} (n={n_cls})",
            zorder=3 if cls_idx == 2 else (2 if cls_idx == 1 else 1),
        )

    ax.set_title("t-SNE Projection of 64-D Fused Multimodal Representations (Test Split)", pad=10)
    ax.set_xlabel("t-SNE Dimension 1")
    ax.set_ylabel("t-SNE Dimension 2")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        loc="best",
        frameon=True,
        facecolor="white",
        edgecolor="#CCCCCC",
        framealpha=0.95,
        title="Ground-Truth Class",
        title_fontsize=9,
    )
    fig.tight_layout()

    tsne_png = OUT_DIR / "fig1_tsne_fused_representations.png"
    tsne_pdf = OUT_DIR / "fig1_tsne_fused_representations.pdf"
    fig.savefig(tsne_png, dpi=300, bbox_inches="tight")
    fig.savefig(tsne_pdf, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved Figure 1: {tsne_png} and {tsne_pdf}")

    # =========================================================================
    # FIGURE 2: Permutation Feature Importance Ranking (24 Process Features)
    # =========================================================================
    n_repeats = 30
    rng = np.random.default_rng(42)
    num_feat_np = num_feat.cpu().numpy()

    importances_f1 = np.zeros((len(EXACT_24_FEATURES), n_repeats), dtype=np.float64)
    importances_acc = np.zeros((len(EXACT_24_FEATURES), n_repeats), dtype=np.float64)

    with torch.no_grad():
        for j in range(len(EXACT_24_FEATURES)):
            for r in range(n_repeats):
                perm_np = num_feat_np.copy()
                perm_np[:, j] = rng.permutation(perm_np[:, j])
                perm_t = torch.tensor(perm_np, dtype=torch.float32, device=device)
                out_perm = fusion_model(
                    code_emb, viva_emb, proc_emb, perm_t,
                    aligned_code=aligned_code, aligned_viva=aligned_viva,
                )
                perm_preds = out_perm["logits"].argmax(dim=-1).cpu().numpy()
                importances_f1[j, r] = base_f1 - f1_score(y_true, perm_preds, average="macro")
                importances_acc[j, r] = base_acc - accuracy_score(y_true, perm_preds)

    mean_f1_drop = importances_f1.mean(axis=1)
    std_f1_drop = importances_f1.std(axis=1)
    mean_acc_drop = importances_acc.mean(axis=1)

    order = np.argsort(mean_f1_drop)[::-1]
    print("\nAll 24 Coding-Process Features by Permutation Importance (Macro-F1 Drop):")
    for rank, j in enumerate(order, 1):
        fname = EXACT_24_FEATURES[j]
        print(f"  {rank:2d}. {FEATURE_DISPLAY_NAMES[fname]:<30} ({fname:<22}) | ΔF1={mean_f1_drop[j]:.5f} ± {std_f1_drop[j]:.5f} | ΔAcc={mean_acc_drop[j]:.5f}")

    all_idx = order[::-1]  # ascending for horizontal bar chart (highest at top)
    all_labels = [FEATURE_DISPLAY_NAMES[EXACT_24_FEATURES[j]] for j in all_idx]
    all_means = mean_f1_drop[all_idx]
    all_stds = std_f1_drop[all_idx]

    fig, ax = plt.subplots(figsize=(7.5, 7.2))
    y_pos = np.arange(len(all_idx))
    bars = ax.barh(
        y_pos,
        all_means,
        xerr=all_stds,
        align="center",
        color="#2B5B84",
        edgecolor="#1A3A54",
        linewidth=0.6,
        ecolor="#444444",
        capsize=2.2,
        height=0.68,
        zorder=3,
    )
    ax.set_yticks(y_pos)
    ax.set_yticklabels(all_labels)
    ax.set_xlabel("Permutation Importance (Mean Macro-F1 Drop ± SD, 30 Repeats)")
    ax.set_title("All 24 Coding-Process Features by Permutation Importance (Test Split)", pad=10)
    ax.axvline(0.0, color="#666666", linewidth=0.8, linestyle="-", zorder=2)
    ax.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Value labels to the right of each bar+error
    x_max = float(np.max(all_means + all_stds))
    ax.set_xlim(min(0.0, float(np.min(all_means - all_stds)) * 1.1), x_max * 1.24 if x_max > 0 else 0.01)
    for bar, mean_v, std_v in zip(bars, all_means, all_stds):
        offset_x = max(mean_v, 0.0) + std_v + (x_max * 0.015 if x_max > 0 else 0.0005)
        ax.text(
            offset_x,
            bar.get_y() + bar.get_height() / 2.0,
            f"{mean_v:.4f}",
            va="center",
            ha="left",
            fontsize=8,
            color="#222222",
        )

    fig.tight_layout()
    imp_png = OUT_DIR / "fig2_process_feature_importance.png"
    imp_pdf = OUT_DIR / "fig2_process_feature_importance.pdf"
    fig.savefig(imp_png, dpi=300, bbox_inches="tight")
    fig.savefig(imp_pdf, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved Figure 2: {imp_png} and {imp_pdf}")


if __name__ == "__main__":
    main()
