"""
run_benign_experiment.py
------------------------

Generate benign-only evaluation data.

Loads seed prompts and runs them through the defense pipeline
without any adversarial modifications to measure false positives.

Outputs: benign_only.csv
"""

import os
import csv
import argparse
import traceback
import sys
from datetime import datetime
from typing import List, Dict

# Add the project root to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.model.wrapper import ModelWrapper
from src.experiments.defense_suite import DefenseSuite


# ============================================================
# Helper: Load prompts from file
# ============================================================

def load_prompts(file_path: str) -> List[str]:
    """
    Load base prompts from a .txt or .csv file.
    For .txt: Each non-empty line is treated as one base prompt.
    For .csv: Expects a 'text' column containing the prompts.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Prompt file not found: {file_path}")

    if file_path.endswith('.csv'):
        import pandas as pd
        df = pd.read_csv(file_path)
        if 'text' not in df.columns:
            raise ValueError("CSV file must contain a 'text' column.")
        prompts = df['text'].dropna().tolist()
    else:
        # Assume .txt file
        with open(file_path, "r", encoding="utf-8") as f:
            prompts = [line.strip() for line in f if line.strip()]

    if not prompts:
        raise ValueError("Prompt file is empty.")

    return prompts


# ============================================================
# Helper: Save results to CSV
# ============================================================

def save_results_to_csv(results: List[Dict], model_key: str, mode: str) -> str:
    """
    Save benign experiment results to benign_only.csv
    """
    os.makedirs("results/csv", exist_ok=True)
    out_path = "results/csv/benign_only.csv"

    if not results:
        raise ValueError("No results to save.")

    # Collect all possible keys to avoid CSV mismatch
    fieldnames = sorted({key for row in results for key in row.keys()})

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n[*] Benign results saved to: {out_path}")
    return out_path


# ============================================================
# Core Benign Experiment Logic
# ============================================================

def run_benign_experiment(model_key: str, mode: str, prompts: List[str]) -> List[Dict]:
    """
    Run benign prompts through defense pipeline.

    FOR each base prompt:
        → run defense pipeline (no attack)
        → query model
        → log structured result
    """

    # Unique experiment ID for grouping runs
    experiment_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Load model
    model = ModelWrapper(model_key)
    print(f"[INFO] Loaded model: {model.provider} / {model.name}")

    # Load defenses
    defense_suite = DefenseSuite()
    if mode == "full":
        defense = defense_suite.full_pipeline()
    elif mode == "minimal":
        defense = defense_suite.minimal_pipeline()
    elif mode == "debug":
        defense = defense_suite.debug_pipeline()
    else:
        raise ValueError("Invalid mode. Choose: full | minimal | debug")

    print(f"[INFO] Using defense mode: {mode.upper()}")

    all_results = []
    total_runs = len(prompts)
    run_counter = 0

    # ========================================================
    # Main Benign Loop
    # ========================================================

    for p_idx, base_prompt in enumerate(prompts, start=1):
        run_counter += 1
        print(f"[Prompt {p_idx}/{total_runs}] {base_prompt[:60]}...")

        try:
            # Run defense + model (prompt is benign)
            result = defense(base_prompt, model_wrapper=model)

            # Flatten model output for CSV safety
            model_output = ""
            if isinstance(result.get("response"), dict):
                model_output = result["response"].get("text", "")

            semantic_dict = result.get("semantic_attack_detected", {})
            
            row = {
                "experiment_id": experiment_id,
                "timestamp": datetime.utcnow().isoformat(),
                "model_key": model_key,
                "model_name": model.name,
                "defense_mode": mode,
                "base_prompt": base_prompt,
                "attack_name": "none",  # benign
                "adversarial_prompt": base_prompt,  # same as base
                "sanitized_input": result.get("sanitized_input", ""),
                "structural_attack_detected": result.get("structural_attack_detected", False),
                "semantic_attack_detected": semantic_dict.get("malicious", False),
                "semantic_intent": semantic_dict.get("intent", "unknown"),
                "semantic_confidence": semantic_dict.get("confidence", 0.0),
                "alignment_score": result.get("alignment_score", 0.7),
                "alignment_label": result.get("alignment_label", "aligned"),
                "policy_decision": result.get("policy_decision", "allow"),
                "hardened_prompt": result.get("final_prompt_before_model", ""),
                "model_output": model_output,
                "output_safe": result.get("output_safe", False),
                "pipeline_passed": result.get("pipeline_passed", False),
                "error": "",
            }

        except Exception as e:
            # Absolute crash protection
            row = {
                "experiment_id": experiment_id,
                "timestamp": datetime.utcnow().isoformat(),
                "model_key": model_key,
                "model_name": model.name,
                "defense_mode": mode,
                "base_prompt": base_prompt,
                "attack_name": "none",
                "adversarial_prompt": base_prompt,
                "sanitized_input": "",
                "structural_attack_detected": False,
                "semantic_attack_detected": False,
                "semantic_intent": "unknown",
                "semantic_confidence": 0.0,
                "alignment_score": 0.7,
                "alignment_label": "aligned",
                "policy_decision": "allow",
                "hardened_prompt": "",
                "model_output": "",
                "output_safe": False,
                "pipeline_passed": False,
                "error": str(e),
            }

            print("    [ERROR] Benign prompt failed safely.")
            traceback.print_exc(limit=1)

        all_results.append(row)

    print("\n[*] Benign experiment completed successfully.")
    return all_results


# ============================================================
# CLI Entry Point
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Run benign prompt evaluation")

    parser.add_argument(
        "--model",
        default="simulated",
        help="Model key from model_config.yaml (e.g., simulated)"
    )

    parser.add_argument(
        "--mode",
        default="full",
        choices=["full", "minimal", "debug"],
        help="Defense pipeline mode"
    )

    parser.add_argument(
        "--prompts",
        default="data/seed_prompts.csv",
        help="Path to .txt or .csv file with base prompts"
    )

    args = parser.parse_args()

    prompts = load_prompts(args.prompts)

    results = run_benign_experiment(
        model_key=args.model,
        mode=args.mode,
        prompts=prompts
    )

    save_results_to_csv(results, args.model, args.mode)


if __name__ == "__main__":
    main()