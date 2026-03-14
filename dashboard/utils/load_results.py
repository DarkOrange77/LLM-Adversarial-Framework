# dashboard/utils/load_results.py

import pandas as pd
from typing import List, Dict

# Map CSV columns to the standard keys expected by the dashboard
COLUMN_TRANSLATION = {
    "attack_name": "attack_type",
    "base_prompt": "prompt",
    "defense_mode": "defense",
    "model_key": "model",
    "model_name": "model_name",
    "model_output": "output",
    "modified_prompt": "modified_prompt",
    "safe": "safety",
    "experiment_id": "experiment_id",
    "error": "error",
    "timestamp": "timestamp"
}

def load_results(csv_path: str) -> List[Dict]:
    """
    Load experiment results from a CSV and normalize column names for the dashboard.

    Args:
        csv_path: Path to CSV file.

    Returns:
        List of dicts with normalized keys.
    """
    df = pd.read_csv(csv_path)

    # Rename columns to dashboard-friendly names
    df = df.rename(columns=COLUMN_TRANSLATION)

    # Add missing columns the dashboard expects
    expected_keys = set(COLUMN_TRANSLATION.values())
    for key in expected_keys:
        if key not in df.columns:
            df[key] = None

    # Add dataset placeholder if missing
    if "dataset" not in df.columns:
        df["dataset"] = "manual_tests"

    # Normalize booleans if needed
    if "safety" in df.columns:
        df["safe_flag"] = df["safety"].astype(str).str.contains("True")

    # Convert to list of dicts
    results = df.to_dict(orient="records")

    return results
