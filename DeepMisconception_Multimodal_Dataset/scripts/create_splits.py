"""
DeepMisconception Group-Based Partitioning Engine (Stage 8)
Splits dataset into 70% Train, 15% Validation, 15% Test.
Groups strictly by scenario_family_id to eliminate data leakage.
"""

import pandas as pd
import numpy as np

def create_group_splits(integrated_df: pd.DataFrame, scenario_families: list, seed: int = 42):
    np.random.seed(seed)
    
    sf_ids = [sf["id"] for sf in scenario_families]
    np.random.shuffle(sf_ids)
    
    n_total_sf = len(sf_ids)
    n_train_sf = int(round(0.70 * n_total_sf))
    n_val_sf = int(round(0.15 * n_total_sf))
    train_sf = set(sf_ids[:n_train_sf])
    val_sf = set(sf_ids[n_train_sf:n_train_sf + n_val_sf])
    test_sf = set(sf_ids[n_train_sf + n_val_sf:])
    
    assert len(train_sf.intersection(val_sf)) == 0, "Leakage between train and val!"
    assert len(train_sf.intersection(test_sf)) == 0, "Leakage between train and test!"
    assert len(val_sf.intersection(test_sf)) == 0, "Leakage between val and test!"
    
    train_mask = integrated_df["scenario_family_id"].isin(train_sf)
    val_mask = integrated_df["scenario_family_id"].isin(val_sf)
    test_mask = integrated_df["scenario_family_id"].isin(test_sf)
    
    train_df = integrated_df[train_mask].copy()
    val_df = integrated_df[val_mask].copy()
    test_df = integrated_df[test_mask].copy()
    
    return {
        "train_df": train_df,
        "val_df": val_df,
        "test_df": test_df,
        "train_sf": train_sf,
        "val_sf": val_sf,
        "test_sf": test_sf
    }
