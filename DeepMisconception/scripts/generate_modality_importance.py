#!/usr/bin/env python3
"""Generate IEEE Access publication-quality Multimodal Feature Importance Ranking figure.

Measures modality-level permutation importance across 30 repetitions on the held-out
synthetic test set (N=627 Sufficient Evidence sessions) using the trained Multimodal
Fusion Transformer (complete_multimodal_model_best.pt).

Three complete modality inputs evaluated:
1. Source-Code Representations (CodeBERT 768-D + Cross-Modal Alignment)
2. Viva-Response Representations (Sentence-Transformer 384-D + Cross-Modal Alignment)
3. Coding-Process Evidence (Process Transformer 64-D + 24 Numerical Process Features)
"""
import sys
from pathlib import Path
import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, accuracy_score

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "DeepMisconception" / "scripts"
MODEL_DIR = REPO_ROOT / "DeepMisconception" / "models" / "complete_multimodal_model"
OUT_DIR = REPO_ROOT / "results" / "figures"

sys.path.insert(0, str(SCRIPTS_DIR))
from train_cross_modal_alignment import CrossModalAlignmentModule
from train_multimodal_pipeline import MultimodalFusionTransformer


def set_ieee_access_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "grid.alpha": 0.35,
    })


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    set_ieee_access_style()
    device = torch.device("cpu")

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

    align_module = CrossModalAlignmentModule().to(device)
    fusion_model = MultimodalFusionTransformer().to(device)
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    fusion_model.load_state_dict(ckpt["model_state"])
    align_module.load_state_dict(ckpt["align_state"])
    align_module.eval()
    fusion_model.eval()

    with torch.no_grad():
        aligned_code_base, aligned_viva_base = align_module(code_emb, viva_emb)
        out_base = fusion_model(
            code_emb, viva_emb, proc_emb, num_feat,
            aligned_code=aligned_code_base, aligned_viva=aligned_viva_base,
        )
        base_preds = out_base["logits"].argmax(dim=-1).cpu().numpy()

    base_f1 = f1_score(y_true, base_preds, average="macro")
    base_acc = accuracy_score(y_true, base_preds)
    print(f"Held-out test split (N={n_samples}) | Baseline Macro-F1={base_f1:.4f}, Accuracy={base_acc:.4f}")

    n_repeats = 30
    rng = np.random.default_rng(42)

    modalities = [
        ("Viva-Response Representations\n(Sentence-Transformer 384-D)", "viva"),
        ("Source-Code Representations\n(CodeBERT 768-D)", "code"),
        ("Coding-Process Evidence\n(Process Transformer 64-D + 24 Features)", "process"),
    ]

    results = []
    with torch.no_grad():
        for label, key in modalities:
            f1_drops = np.zeros(n_repeats, dtype=np.float64)
            acc_drops = np.zeros(n_repeats, dtype=np.float64)

            for r in range(n_repeats):
                perm = torch.tensor(rng.permutation(n_samples), dtype=torch.long, device=device)
                if key == "code":
                    c_in = code_emb[perm]
                    v_in = viva_emb
                    p_in = proc_emb
                    n_in = num_feat
                    ac, av = align_module(c_in, v_in)
                elif key == "viva":
                    c_in = code_emb
                    v_in = viva_emb[perm]
                    p_in = proc_emb
                    n_in = num_feat
                    ac, av = align_module(c_in, v_in)
                else:  # process (both 64-D Process Transformer embedding + 24 numerical features together)
                    c_in = code_emb
                    v_in = viva_emb
                    p_in = proc_emb[perm]
                    n_in = num_feat[perm]
                    ac, av = aligned_code_base, aligned_viva_base

                out_p = fusion_model(
                    c_in, v_in, p_in, n_in,
                    aligned_code=ac, aligned_viva=av,
                )
                preds_p = out_p["logits"].argmax(dim=-1).cpu().numpy()
                f1_drops[r] = base_f1 - f1_score(y_true, preds_p, average="macro")
                acc_drops[r] = base_acc - accuracy_score(y_true, preds_p)

            results.append({
                "label": label,
                "key": key,
                "mean_f1_drop": float(f1_drops.mean()),
                "std_f1_drop": float(f1_drops.std(ddof=1)),
                "min_f1_drop": float(f1_drops.min()),
                "max_f1_drop": float(f1_drops.max()),
                "mean_acc_drop": float(acc_drops.mean()),
                "std_acc_drop": float(acc_drops.std(ddof=1)),
            })

    # Rank descending by mean Macro-F1 drop
    results.sort(key=lambda x: x["mean_f1_drop"], reverse=True)

    print("\nModality-Level Permutation Importance (30 Repeats, Held-Out Test Split):")
    for rank, r in enumerate(results, 1):
        clean_name = r["label"].replace("\n", " ")
        print(
            f"  {rank}. {clean_name:<62} | "
            f"ΔMacro-F1 = {r['mean_f1_drop']:+.4f} ± {r['std_f1_drop']:.4f} "
            f"(range [{r['min_f1_drop']:+.4f}, {r['max_f1_drop']:+.4f}]) | "
            f"ΔAcc = {r['mean_acc_drop']:+.4f} ± {r['std_acc_drop']:.4f}"
        )

    # Plot ascending so rank #1 is at the top
    plot_items = results[::-1]
    labels = [x["label"] for x in plot_items]
    means = [x["mean_f1_drop"] for x in plot_items]
    stds = [x["std_f1_drop"] for x in plot_items]

    color_map = {
        "viva": "#0072B2",
        "code": "#2B5B84",
        "process": "#4A7C59",
    }
    colors = [color_map[x["key"]] for x in plot_items]

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    y_pos = np.arange(len(plot_items))

    bars = ax.barh(
        y_pos,
        means,
        xerr=stds,
        align="center",
        color=colors,
        edgecolor="#1A1A1A",
        linewidth=0.7,
        ecolor="#222222",
        capsize=4.0,
        height=0.52,
        zorder=3,
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Permutation Importance (Mean Macro-F1 Drop ± SD, 30 Repeats)")
    ax.set_title("Multimodal Feature Importance Ranking on Held-Out Test Split (N = 627)", pad=10)
    ax.axvline(0.0, color="#666666", linewidth=0.8, linestyle="--", zorder=2)
    ax.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    max_extent = max(m + s for m, s in zip(means, stds))
    min_extent = min(0.0, min(m - s for m, s in zip(means, stds)))
    span = max_extent - min_extent
    ax.set_xlim(min_extent - 0.04 * span, max_extent + 0.24 * span)

    for bar, mean_v, std_v in zip(bars, means, stds):
        text_x = max(mean_v, 0.0) + std_v + 0.02 * span
        ax.text(
            text_x,
            bar.get_y() + bar.get_height() / 2.0,
            f"{mean_v:+.4f} ± {std_v:.4f}",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color="#222222",
        )

    fig.tight_layout()
    png_path = OUT_DIR / "fig3_multimodal_modality_importance.png"
    pdf_path = OUT_DIR / "fig3_multimodal_modality_importance.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved IEEE Access figure:\n  - {png_path}\n  - {pdf_path}")


if __name__ == "__main__":
    main()
