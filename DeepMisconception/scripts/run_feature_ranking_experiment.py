#!/usr/bin/env python3
"""Standalone Feature-Ranking Experiment for DeepMisconception (20 Permutations).

Loads the existing trained checkpoints without retraining or modifying weights:
- CombinedProcessTransformer (combined_process_transformer_best.pt)
- NumericalProcessBaseline   (numerical_baseline_best.pt)
- MultimodalFusionTransformer + CrossModalAlignmentModule (complete_multimodal_model_best.pt)

Evaluates all 24 coding-process features on the held-out synthetic test split
(DeepMisconception_Corrected_Dataset, grouped by scenario_family_id, Sufficient
Evidence N=627) using training-split normalization (normalization_stats.json).

Outputs:
- results/feature_importance_24.csv
- results/figures/process_feature_ranking_24.png (300 DPI)
- results/figures/process_feature_ranking_24.pdf (Vector PDF)
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from sklearn.metrics import f1_score, accuracy_score

REPO_ROOT = Path(__file__).resolve().parents[2]
MM_SCRIPTS_DIR = REPO_ROOT / "DeepMisconception" / "scripts"
MM_MODEL_DIR = REPO_ROOT / "DeepMisconception" / "models" / "complete_multimodal_model"
PROC_SCRIPTS_DIR = REPO_ROOT / "process_transformer_results" / "scripts"
PROC_CKPT_DIR = REPO_ROOT / "process_transformer_results" / "checkpoints"
OUT_RESULTS_DIR = REPO_ROOT / "results"
OUT_FIG_DIR = OUT_RESULTS_DIR / "figures"

sys.path.insert(0, str(MM_SCRIPTS_DIR))
sys.path.insert(0, str(PROC_SCRIPTS_DIR))

from train_cross_modal_alignment import CrossModalAlignmentModule
from train_multimodal_pipeline import MultimodalFusionTransformer
from process_model_and_dataset import (
    ProcessDataset,
    CombinedProcessTransformer,
    NumericalProcessBaseline,
    EXACT_24_FEATURES,
)

FEATURE_GROUPS = {
    "n_events": "Event Volume",
    "duration_s": "Event Volume",
    "n_insert": "Editing Activity",
    "n_edit": "Editing Activity",
    "n_delete": "Editing Activity",
    "n_paste": "Editing Activity",
    "typed_chars": "Editing Activity",
    "paste_chars": "Editing Activity",
    "paste_char_ratio": "Editing Activity",
    "largest_insert_share": "Editing Activity",
    "n_runs": "Execution",
    "n_syntax_errors": "Execution",
    "n_runtime_errors": "Execution",
    "n_errors": "Execution",
    "n_debug_actions": "Debugging & Testing",
    "n_tests": "Debugging & Testing",
    "n_test_pass": "Debugging & Testing",
    "n_revisions": "Debugging & Testing",
    "n_errors_resolved": "Debugging & Testing",
    "idle_total_s": "Temporal Behaviour",
    "max_idle_s": "Temporal Behaviour",
    "mean_gap_s": "Temporal Behaviour",
    "time_to_first_run_s": "Temporal Behaviour",
    "final_state_pass": "Final State",
}

GROUP_COLORS = {
    "Final State": "#D55E00",          # Vermilion / Orange-Red
    "Editing Activity": "#0072B2",     # Academic Blue
    "Debugging & Testing": "#009E73",  # Bluish Green
    "Temporal Behaviour": "#CC79A7",   # Reddish Purple
    "Execution": "#E69F00",            # Amber / Orange
    "Event Volume": "#56B4E9",         # Sky Blue
}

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


def set_publication_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
        "font.size": 9.5,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.2,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "grid.alpha": 0.35,
    })


def main():
    OUT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
    set_publication_style()
    device = torch.device("cpu")

    feats_path = MM_MODEL_DIR / "precomputed_multimodal_features.pt"
    mm_ckpt_path = MM_MODEL_DIR / "complete_multimodal_model_best.pt"
    proc_ckpt_path = PROC_CKPT_DIR / "combined_process_transformer_best.pt"
    num_ckpt_path = PROC_CKPT_DIR / "numerical_baseline_best.pt"
    norm_path = PROC_CKPT_DIR / "normalization_stats.json"
    vocab_path = PROC_CKPT_DIR / "event_vocab.json"
    dataset_dir = REPO_ROOT / "DeepMisconception_Corrected_Dataset"

    for p in [feats_path, mm_ckpt_path, proc_ckpt_path, num_ckpt_path, norm_path, vocab_path, dataset_dir]:
        if not p.exists():
            raise FileNotFoundError(f"Missing required artifact: {p}")

    with open(norm_path) as f:
        norm_stats = json.load(f)
    with open(vocab_path) as f:
        vocab = json.load(f)

    # Load held-out test split (Sufficient Evidence, grouped by scenario_family_id)
    bundle = torch.load(feats_path, map_location=device, weights_only=False)["test"]
    mask = bundle["is_sufficient"]
    test_sids = [sid for sid, m in zip(bundle["session_ids"], mask.tolist()) if m]
    code_emb = bundle["code_embeddings"][mask].to(device)
    viva_emb = bundle["viva_embeddings"][mask].to(device)
    num_feat_cached = bundle["numerical_features"][mask].to(device)
    y_true = bundle["labels"][mask].cpu().numpy()
    n_samples = len(y_true)

    proc_ds = ProcessDataset(
        partition="test",
        dataset_dir=str(dataset_dir),
        max_seq_len=32,
        norm_stats=norm_stats,
        vocab=vocab,
        filter_sufficient_evidence=True,
    )
    ds_map = {proc_ds[i]["session_id"]: proc_ds[i] for i in range(len(proc_ds))}
    aligned_items = [ds_map[sid] for sid in test_sids]

    event_ids = torch.stack([it["event_ids"] for it in aligned_items]).to(device)
    time_features = torch.stack([it["time_features"] for it in aligned_items]).to(device)
    event_mask = torch.stack([it["mask"] for it in aligned_items]).to(device)
    num_feat = torch.stack([it["num_features"] for it in aligned_items]).to(device)
    assert float((num_feat - num_feat_cached).abs().max()) < 1e-4

    # Load trained models
    align_module = CrossModalAlignmentModule().to(device)
    fusion_model = MultimodalFusionTransformer().to(device)
    mm_ckpt = torch.load(mm_ckpt_path, map_location=device, weights_only=False)
    fusion_model.load_state_dict(mm_ckpt["model_state"])
    align_module.load_state_dict(mm_ckpt["align_state"])
    align_module.eval()
    fusion_model.eval()

    proc_model = CombinedProcessTransformer(vocab_size=len(vocab), in_features=24, d_model=64, num_classes=3).to(device)
    proc_ckpt = torch.load(proc_ckpt_path, map_location=device, weights_only=False)
    proc_model.load_state_dict(proc_ckpt["model_state"])
    proc_model.eval()

    num_model = NumericalProcessBaseline(in_features=24, num_classes=3).to(device)
    num_ckpt = torch.load(num_ckpt_path, map_location=device, weights_only=False)
    num_model.load_state_dict(num_ckpt["model_state"])
    num_model.eval()

    # Baseline predictions
    with torch.no_grad():
        aligned_code, aligned_viva = align_module(code_emb, viva_emb)
        proc_out_base = proc_model(event_ids, time_features, event_mask, num_feat)
        proc_emb_base = proc_out_base["process_embedding"]
        proc_base_f1 = f1_score(y_true, proc_out_base["logits"].argmax(dim=-1).cpu().numpy(), average="macro")

        num_base_preds = num_model(num_feat)["logits"].argmax(dim=-1).cpu().numpy()
        num_base_f1 = f1_score(y_true, num_base_preds, average="macro")

        mm_base_preds = fusion_model(
            code_emb, viva_emb, proc_emb_base, num_feat,
            aligned_code=aligned_code, aligned_viva=aligned_viva,
        )["logits"].argmax(dim=-1).cpu().numpy()
        mm_base_f1 = f1_score(y_true, mm_base_preds, average="macro")

    print(f"Held-out test split (N={n_samples}) | Baselines (Macro-F1):")
    print(f"  CombinedProcessTransformer : {proc_base_f1:.4f}")
    print(f"  NumericalProcessBaseline   : {num_base_f1:.4f}")
    print(f"  MultimodalFusionTransformer: {mm_base_f1:.4f}")

    # 20 permutations per feature
    n_repeats = 20
    rng = np.random.default_rng(42)
    num_feat_np = num_feat.cpu().numpy()

    proc_drops = np.zeros((24, n_repeats), dtype=np.float64)
    num_branch_drops = np.zeros((24, n_repeats), dtype=np.float64)
    mm_e2e_drops = np.zeros((24, n_repeats), dtype=np.float64)
    mm_num_only_drops = np.zeros((24, n_repeats), dtype=np.float64)

    with torch.no_grad():
        for j in range(24):
            for r in range(n_repeats):
                perm_np = num_feat_np.copy()
                perm_np[:, j] = rng.permutation(perm_np[:, j])
                perm_t = torch.tensor(perm_np, dtype=torch.float32, device=device)

                # 1. Process Transformer (event sequence + permuted num_feat)
                p_out = proc_model(event_ids, time_features, event_mask, perm_t)
                p_preds = p_out["logits"].argmax(dim=-1).cpu().numpy()
                proc_drops[j, r] = proc_base_f1 - f1_score(y_true, p_preds, average="macro")

                # 2. Separate Numerical-Feature Branch (NumericalProcessBaseline)
                n_preds = num_model(perm_t)["logits"].argmax(dim=-1).cpu().numpy()
                num_branch_drops[j, r] = num_base_f1 - f1_score(y_true, n_preds, average="macro")

                # 3. Multimodal End-to-End (recomputing proc_emb + permuted num_feat)
                mm_e2e_preds = fusion_model(
                    code_emb, viva_emb, p_out["process_embedding"], perm_t,
                    aligned_code=aligned_code, aligned_viva=aligned_viva,
                )["logits"].argmax(dim=-1).cpu().numpy()
                mm_e2e_drops[j, r] = mm_base_f1 - f1_score(y_true, mm_e2e_preds, average="macro")

                # 4. Multimodal Numerical-Branch Only (fixed proc_emb_base)
                mm_num_preds = fusion_model(
                    code_emb, viva_emb, proc_emb_base, perm_t,
                    aligned_code=aligned_code, aligned_viva=aligned_viva,
                )["logits"].argmax(dim=-1).cpu().numpy()
                mm_num_only_drops[j, r] = mm_base_f1 - f1_score(y_true, mm_num_preds, average="macro")

    rows = []
    for j, fname in enumerate(EXACT_24_FEATURES):
        rows.append({
            "feature": fname,
            "display_name": FEATURE_DISPLAY_NAMES[fname],
            "category": FEATURE_GROUPS[fname],
            "proc_transformer_delta_f1_mean": float(proc_drops[j].mean()),
            "proc_transformer_delta_f1_std": float(proc_drops[j].std(ddof=1)),
            "num_branch_delta_f1_mean": float(num_branch_drops[j].mean()),
            "num_branch_delta_f1_std": float(num_branch_drops[j].std(ddof=1)),
            "mm_e2e_delta_f1_mean": float(mm_e2e_drops[j].mean()),
            "mm_e2e_delta_f1_std": float(mm_e2e_drops[j].std(ddof=1)),
            "mm_num_only_delta_f1_mean": float(mm_num_only_drops[j].mean()),
            "mm_num_only_delta_f1_std": float(mm_num_only_drops[j].std(ddof=1)),
        })

    df_rank = pd.DataFrame(rows).sort_values(by="proc_transformer_delta_f1_mean", ascending=False).reset_index(drop=True)
    df_rank.insert(0, "rank", np.arange(1, len(df_rank) + 1))

    csv_path = OUT_RESULTS_DIR / "feature_importance_24.csv"
    df_rank.to_csv(csv_path, index=False)
    print(f"\nSaved CSV (20 repeats): {csv_path}")

    # =========================================================================
    # Publication-Quality Descending Bar Chart with Top-10 Dotted Box & Zoom Inset
    # =========================================================================
    # For horizontal bar chart, y=0 is bottom and y=23 is top, so reverse df_rank
    df_plot = df_rank.iloc[::-1].reset_index(drop=True)
    y_pos = np.arange(len(df_plot))
    means = df_plot["proc_transformer_delta_f1_mean"].values
    stds = df_plot["proc_transformer_delta_f1_std"].values
    colors = [GROUP_COLORS[cat] for cat in df_plot["category"]]

    fig, ax = plt.subplots(figsize=(8.6, 7.6))
    bars = ax.barh(
        y_pos,
        means,
        xerr=stds,
        align="center",
        color=colors,
        edgecolor="#222222",
        linewidth=0.55,
        ecolor="#333333",
        capsize=2.2,
        height=0.68,
        zorder=3,
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(df_plot["display_name"])
    ax.set_xlabel("Permutation Importance (Mean Macro-F1 Decrease ± SD, 20 Repeats)")
    ax.set_title("Coding-Process Feature Ranking by Behavioural Category", pad=10)
    ax.axvline(0.0, color="#666666", linewidth=0.8, linestyle="--", zorder=2)
    ax.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    max_x = float(np.max(means + stds))
    ax.set_xlim(-0.004, max_x * 1.15)
    ax.set_ylim(-0.7, 23.8)

    # Blue dotted rectangle highlighting Top 10 features (y indices 14 to 23)
    rect = Rectangle(
        (-0.0025, 13.5),
        max_x * 1.10,
        10.0,
        fill=False,
        edgecolor="#1f77b4",
        linestyle=":",
        linewidth=1.8,
        zorder=4,
    )
    ax.add_patch(rect)
    ax.text(
        max_x * 1.06,
        13.7,
        "Top 10 Features",
        color="#1f77b4",
        fontsize=8.5,
        fontweight="bold",
        ha="right",
        va="bottom",
    )

    # Zoomed inset showing ranks 2..10 in detail (so bars 2-10 are clearly comparable beside rank #1)
    ax_ins = inset_axes(ax, width="44%", height="42%", loc="center right", borderpad=1.8)
    df_ins = df_rank.iloc[1:10].iloc[::-1].reset_index(drop=True)  # ranks 10..2 ascending
    y_ins = np.arange(len(df_ins))
    m_ins = df_ins["proc_transformer_delta_f1_mean"].values
    s_ins = df_ins["proc_transformer_delta_f1_std"].values
    c_ins = [GROUP_COLORS[cat] for cat in df_ins["category"]]

    ax_ins.barh(
        y_ins,
        m_ins,
        xerr=s_ins,
        align="center",
        color=c_ins,
        edgecolor="#222222",
        linewidth=0.5,
        ecolor="#333333",
        capsize=2.0,
        height=0.66,
        zorder=3,
    )
    ax_ins.set_yticks(y_ins)
    ax_ins.set_yticklabels([f"#{r} {n}" for r, n in zip(df_ins["rank"], df_ins["display_name"])], fontsize=7.2)
    ax_ins.set_title("Zoomed Inset: Ranks #2 – #10", fontsize=8.5, fontweight="bold", pad=4)
    ax_ins.tick_params(axis="x", labelsize=7.2)
    ax_ins.set_xlim(0.0, float(np.max(m_ins + s_ins)) * 1.15)
    ax_ins.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax_ins.spines["top"].set_visible(False)
    ax_ins.spines["right"].set_visible(False)
    for spine in ["left", "bottom"]:
        ax_ins.spines[spine].set_color("#1f77b4")
        ax_ins.spines[spine].set_linewidth(0.9)

    # Behavioural Category Legend (lower right)
    legend_handles = [
        Patch(facecolor=GROUP_COLORS[g], edgecolor="#222222", linewidth=0.5, label=g)
        for g in GROUP_COLORS
    ]
    legend_handles.append(
        Patch(facecolor="none", edgecolor="#1f77b4", linestyle=":", linewidth=1.6, label="Top 10 Highlight")
    )
    ax.legend(
        handles=legend_handles,
        loc="lower right",
        frameon=True,
        facecolor="white",
        edgecolor="#CCCCCC",
        framealpha=0.96,
        title="Behavioural Category",
        title_fontsize=8.5,
    )

    fig.tight_layout()
    png_path = OUT_FIG_DIR / "process_feature_ranking_24.png"
    pdf_path = OUT_FIG_DIR / "process_feature_ranking_24.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved publication figures:\n  - {png_path}\n  - {pdf_path}")


if __name__ == "__main__":
    main()
