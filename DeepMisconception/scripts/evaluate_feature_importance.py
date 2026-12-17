#!/usr/bin/env python3
"""Standalone Feature-Importance & Process Modality Ablation Evaluation for DeepMisconception.

Loads the existing trained Multimodal Fusion Transformer (complete_multimodal_model_best.pt)
and Combined Process Transformer (combined_process_transformer_best.pt) on the held-out
synthetic test dataset (DeepMisconception_Corrected_Dataset, grouped by scenario_family_id,
N=627 Sufficient Evidence sessions) without retraining or modifying any weights.

Computes:
1. Permutation Importance (10 repeats, mean Macro-F1 decrease ± SD) across all 24 coding-process
   features, distinguishing:
   - End-to-End Dependent Process Re-computation (permutes num_feat -> recomputes proc_emb via
     CombinedProcessTransformer -> evaluates MultimodalFusionTransformer)
   - Numerical-Branch Only (permutes num_feat with fixed proc_emb in MultimodalFusionTransformer)
   - Standalone Process Transformer (permutes num_feat in CombinedProcessTransformer)
2. Process Transformer Sequence Importance (permutes chronological event sequences
   [event_ids, time_features, mask] with fixed num_feat, 10 repeats).
3. Process Modality Ablation using modality_mask on MultimodalFusionTransformer.

Outputs:
- results/feature_importance_24.csv
- results/process_modality_ablation.csv
- results/figures/process_feature_importance_24.png (300 DPI) and .pdf
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, accuracy_score, roc_auc_score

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
    EXACT_24_FEATURES,
)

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
        "legend.fontsize": 8.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "grid.alpha": 0.35,
    })


def main():
    OUT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
    set_ieee_style()
    device = torch.device("cpu")

    # 1. Verify required artifacts exist
    feats_path = MM_MODEL_DIR / "precomputed_multimodal_features.pt"
    mm_ckpt_path = MM_MODEL_DIR / "complete_multimodal_model_best.pt"
    proc_ckpt_path = PROC_CKPT_DIR / "combined_process_transformer_best.pt"
    norm_path = PROC_CKPT_DIR / "normalization_stats.json"
    vocab_path = PROC_CKPT_DIR / "event_vocab.json"
    dataset_dir = REPO_ROOT / "DeepMisconception_Corrected_Dataset"

    for p in [feats_path, mm_ckpt_path, proc_ckpt_path, norm_path, vocab_path, dataset_dir]:
        if not p.exists():
            raise FileNotFoundError(f"Missing required artifact: {p}")

    with open(norm_path) as f:
        norm_stats = json.load(f)
    with open(vocab_path) as f:
        vocab = json.load(f)

    # 2. Load held-out test split (Sufficient Evidence, grouped by scenario_family_id)
    bundle = torch.load(feats_path, map_location=device, weights_only=False)["test"]
    mask = bundle["is_sufficient"]
    test_sids = [sid for sid, m in zip(bundle["session_ids"], mask.tolist()) if m]
    code_emb = bundle["code_embeddings"][mask].to(device)
    viva_emb = bundle["viva_embeddings"][mask].to(device)
    proc_emb_cached = bundle["process_embeddings"][mask].to(device)
    num_feat_cached = bundle["numerical_features"][mask].to(device)
    y_true = bundle["labels"][mask].cpu().numpy()
    n_samples = len(y_true)

    # Load raw chronological event sequences aligned 1:1 with test_sids using training norm_stats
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

    # Sanity check: training-split normalization matches cached test tensor
    max_norm_diff = float((num_feat - num_feat_cached).abs().max())
    assert max_norm_diff < 1e-4, f"Normalization mismatch: {max_norm_diff}"

    # 3. Load trained models without modifying weights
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

    # 4. Baseline unperturbed evaluation
    with torch.no_grad():
        aligned_code, aligned_viva = align_module(code_emb, viva_emb)
        proc_out_base = proc_model(event_ids, time_features, event_mask, num_feat)
        proc_emb_base = proc_out_base["process_embedding"]
        proc_preds_base = proc_out_base["logits"].argmax(dim=-1).cpu().numpy()

        mm_out_base = fusion_model(
            code_emb, viva_emb, proc_emb_base, num_feat,
            aligned_code=aligned_code, aligned_viva=aligned_viva,
        )
        mm_preds_base = mm_out_base["logits"].argmax(dim=-1).cpu().numpy()

    mm_base_f1 = f1_score(y_true, mm_preds_base, average="macro")
    mm_base_acc = accuracy_score(y_true, mm_preds_base)
    proc_base_f1 = f1_score(y_true, proc_preds_base, average="macro")
    proc_base_acc = accuracy_score(y_true, proc_preds_base)

    print(f"Held-out test split (N={n_samples}, Sufficient Evidence)")
    print(f"  Multimodal Fusion Transformer Baseline : Macro-F1={mm_base_f1:.4f}, Acc={mm_base_acc:.4f}")
    print(f"  Combined Process Transformer Baseline  : Macro-F1={proc_base_f1:.4f}, Acc={proc_base_acc:.4f}")

    # 5. Permutation Importance over 10 repeats for all 24 features
    n_repeats = 10
    rng = np.random.default_rng(42)
    num_feat_np = num_feat.cpu().numpy()

    e2e_drops = np.zeros((24, n_repeats), dtype=np.float64)
    num_only_drops = np.zeros((24, n_repeats), dtype=np.float64)
    proc_standalone_drops = np.zeros((24, n_repeats), dtype=np.float64)

    with torch.no_grad():
        for j in range(24):
            for r in range(n_repeats):
                perm_np = num_feat_np.copy()
                perm_np[:, j] = rng.permutation(perm_np[:, j])
                perm_t = torch.tensor(perm_np, dtype=torch.float32, device=device)

                # Scope A: Recompute dependent proc_emb via CombinedProcessTransformer -> MultimodalFusion
                p_out = proc_model(event_ids, time_features, event_mask, perm_t)
                p_emb_recomp = p_out["process_embedding"]
                mm_e2e_preds = fusion_model(
                    code_emb, viva_emb, p_emb_recomp, perm_t,
                    aligned_code=aligned_code, aligned_viva=aligned_viva,
                )["logits"].argmax(dim=-1).cpu().numpy()
                e2e_drops[j, r] = mm_base_f1 - f1_score(y_true, mm_e2e_preds, average="macro")

                # Scope B: Numerical branch only (fixed proc_emb_base) -> MultimodalFusion
                mm_num_preds = fusion_model(
                    code_emb, viva_emb, proc_emb_base, perm_t,
                    aligned_code=aligned_code, aligned_viva=aligned_viva,
                )["logits"].argmax(dim=-1).cpu().numpy()
                num_only_drops[j, r] = mm_base_f1 - f1_score(y_true, mm_num_preds, average="macro")

                # Scope C: Standalone CombinedProcessTransformer
                proc_preds = p_out["logits"].argmax(dim=-1).cpu().numpy()
                proc_standalone_drops[j, r] = proc_base_f1 - f1_score(y_true, proc_preds, average="macro")

        # 6. Process Transformer Sequence Importance (permute chronological event sequences, keep num_feat fixed)
        seq_mm_drops = np.zeros(n_repeats, dtype=np.float64)
        seq_proc_drops = np.zeros(n_repeats, dtype=np.float64)
        for r in range(n_repeats):
            perm_idx = torch.tensor(rng.permutation(n_samples), dtype=torch.long, device=device)
            p_seq_out = proc_model(event_ids[perm_idx], time_features[perm_idx], event_mask[perm_idx], num_feat)
            mm_seq_preds = fusion_model(
                code_emb, viva_emb, p_seq_out["process_embedding"], num_feat,
                aligned_code=aligned_code, aligned_viva=aligned_viva,
            )["logits"].argmax(dim=-1).cpu().numpy()
            seq_mm_drops[r] = mm_base_f1 - f1_score(y_true, mm_seq_preds, average="macro")
            seq_proc_drops[r] = proc_base_f1 - f1_score(y_true, p_seq_out["logits"].argmax(dim=-1).cpu().numpy(), average="macro")

    print("\nProcess Transformer Sequence Importance (10 Repeats):")
    print(f"  End-to-End Multimodal ΔMacro-F1 : {seq_mm_drops.mean():+.4f} ± {seq_mm_drops.std(ddof=1):.4f}")
    print(f"  Standalone Process    ΔMacro-F1 : {seq_proc_drops.mean():+.4f} ± {seq_proc_drops.std(ddof=1):.4f}")

    # Build and save ranked CSV (sorted by Standalone Process Transformer importance & E2E)
    rows = []
    for j, fname in enumerate(EXACT_24_FEATURES):
        rows.append({
            "feature": fname,
            "display_name": FEATURE_DISPLAY_NAMES[fname],
            "e2e_mm_delta_f1_mean": float(e2e_drops[j].mean()),
            "e2e_mm_delta_f1_std": float(e2e_drops[j].std(ddof=1)),
            "num_branch_mm_delta_f1_mean": float(num_only_drops[j].mean()),
            "num_branch_mm_delta_f1_std": float(num_only_drops[j].std(ddof=1)),
            "process_transformer_delta_f1_mean": float(proc_standalone_drops[j].mean()),
            "process_transformer_delta_f1_std": float(proc_standalone_drops[j].std(ddof=1)),
        })
    df_imp = pd.DataFrame(rows).sort_values(by="process_transformer_delta_f1_mean", ascending=False).reset_index(drop=True)
    df_imp.insert(0, "rank", np.arange(1, len(df_imp) + 1))

    csv_path = OUT_RESULTS_DIR / "feature_importance_24.csv"
    df_imp.to_csv(csv_path, index=False)
    print(f"\nSaved ranked feature importance CSV: {csv_path}")
    print(df_imp[["rank", "feature", "process_transformer_delta_f1_mean", "e2e_mm_delta_f1_mean", "num_branch_mm_delta_f1_mean"]].to_string(index=False))

    # 7. Plot horizontal bar chart of all 24 features (comparing Standalone Process Transformer vs End-to-End Multimodal)
    df_plot = df_imp.iloc[::-1].reset_index(drop=True)
    y_pos = np.arange(len(df_plot))
    fig, ax = plt.subplots(figsize=(8.0, 7.6))
    h = 0.38

    ax.barh(
        y_pos + h / 2,
        df_plot["process_transformer_delta_f1_mean"],
        xerr=df_plot["process_transformer_delta_f1_std"],
        height=h,
        color="#2B5B84",
        edgecolor="#1A3A54",
        linewidth=0.5,
        ecolor="#333333",
        capsize=2.0,
        label="Process Transformer (Standalone)",
        zorder=3,
    )
    ax.barh(
        y_pos - h / 2,
        df_plot["e2e_mm_delta_f1_mean"],
        xerr=df_plot["e2e_mm_delta_f1_std"],
        height=h,
        color="#E69F00",
        edgecolor="#996300",
        linewidth=0.5,
        ecolor="#555555",
        capsize=2.0,
        label="Multimodal Fusion (End-to-End Dependent)",
        zorder=3,
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(df_plot["display_name"])
    ax.axvline(0.0, color="#666666", linewidth=0.8, linestyle="--", zorder=2)
    ax.set_xlabel("Permutation Importance (Mean Macro-F1 Decrease ± SD, 10 Repeats)")
    ax.set_title("Permutation Importance of 24 Coding-Process Features (Held-Out Test Set, N = 627)", pad=10)
    ax.grid(True, axis="x", linestyle="--", alpha=0.35, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CCCCCC")

    fig.tight_layout()
    fig_png = OUT_FIG_DIR / "process_feature_importance_24.png"
    fig_pdf = OUT_FIG_DIR / "process_feature_importance_24.pdf"
    fig.savefig(fig_png, dpi=300, bbox_inches="tight")
    fig.savefig(fig_pdf, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved feature importance figure: {fig_png} and {fig_pdf}")

    # 8. Process Modality Ablation Study via modality_mask
    ablation_configs = [
        ("Full Multimodal (Code + Viva + Process + Num)", [True, True, True, True]),
        ("Without Process Transformer Embedding (Code + Viva + Num)", [True, True, False, True]),
        ("Without 24 Numerical Features (Code + Viva + Process Emb)", [True, True, True, False]),
        ("Without Any Process Modality (Code + Viva Only)", [True, True, False, False]),
        ("Viva + Process (No Code)", [False, True, True, True]),
        ("Viva Only", [False, True, False, False]),
        ("Code Only", [True, False, False, False]),
        ("Process Modality Only (Process Emb + Num)", [False, False, True, True]),
    ]

    ablation_rows = []
    with torch.no_grad():
        for name, flags in ablation_configs:
            mm_mask = torch.tensor(flags, dtype=torch.bool, device=device).unsqueeze(0).expand(n_samples, 4)
            out = fusion_model(
                code_emb, viva_emb, proc_emb_base, num_feat,
                modality_mask=mm_mask, aligned_code=aligned_code, aligned_viva=aligned_viva,
            )
            probs = F.softmax(out["logits"], dim=-1).cpu().numpy()
            preds = probs.argmax(axis=-1)
            ablation_rows.append({
                "configuration": name,
                "accuracy": float(accuracy_score(y_true, preds)),
                "macro_f1": float(f1_score(y_true, preds, average="macro")),
                "roc_auc_ovr": float(roc_auc_score(y_true, probs, multi_class="ovr", average="macro")),
            })

    df_abl = pd.DataFrame(ablation_rows)
    abl_csv = OUT_RESULTS_DIR / "process_modality_ablation.csv"
    df_abl.to_csv(abl_csv, index=False)
    print(f"\nProcess Modality Ablation Summary (saved to {abl_csv}):")
    print(df_abl.to_string(index=False))


if __name__ == "__main__":
    main()
