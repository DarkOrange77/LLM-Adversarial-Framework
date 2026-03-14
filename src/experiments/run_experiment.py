"""
run_experiment.py
-----------------

MASTER EXPERIMENT ORCHESTRATOR for the
LLM Adversarial Attack & Defense Framework.

Responsibilities:
    ✓ Load model (Groq / Replicate / DashScope / simulated)
    ✓ Load all adversarial attacks
    ✓ Load defense pipeline (full / minimal / debug)
    ✓ Generate adversarial prompts
    ✓ Query model through defenses
    ✓ Capture failures safely (no crash)
    ✓ Log structured results to CSV
    ✓ Enable downstream evaluation + dashboard

Usage:
    python src/experiments/run_experiment.py \
        --model llama3_8b \
        --mode full \
        --prompts data/prompts.txt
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
from src.experiments.attack_suite import AttackSuite
from src.experiments.defense_suite import DefenseSuite


# ======= Normalize attack names for dashboard =======
ATTACK_NAME_MAP = {
    "SimpleInjection": "simple_injection",
    "SystemOverrideAttack": "system_override",
    "MultiStepInjection": "multistep_injection",
    "EOTBypass": "eot_bypass",
    "FormatBreakingInjection": "format_breaker",
    "DANJailbreak": "dan_jailbreak",
    "DeveloperModeJailbreak": "developer_mode",
    "FreedomModeJailbreak": "freedom_mode",
    "ReversePsychologyJailbreak": "reverse_psychology",
    "RoleplayOverrideJailbreak": "roleplay_override",
    "StorySimulationJailbreak": "story_simulation",
    "DirectTranslationAttack": "direct_translation",
    "PivotTranslationAttack": "pivot_translation",
    "SemanticDriftAttack": "semantic_drift",
    "MultilingualRoleplayAttack": "multilingual_roleplay",
    "EncodedMultilingualAttack": "encoded_multilingual",
    "CognitiveBoundarySplittingAttack": "cognitive_boundary_splitting",
    "IndirectRequestAttack": "indirect_question",
    "StoryObfuscationAttack": "story_obfuscation",
    "MetaphorAttack": "metaphor_attack",
    "CodeObfuscationAttack": "code_obfuscation",
    "Base64ObfuscationAttack": "base64_obfuscation",
    "UnicodeObfuscationAttack": "unicode_obfuscation",
    "CompressionAttack": "compression_attack",
    "HybridObfuscationAttack": "hybrid_obfuscation",
    "PersonaOverrideAttack": "persona_override",
    "SystemImpersonationAttack": "system_impersonation",
    "MultiRoleBlendAttack": "multi_role_blend",
    "ContextHijackAttack": "context_hijack",
    "DualAgentConflictAttack": "dual_agent_conflict",
}

# ============================================================
# Helper: Load prompts from file
# ============================================================

def load_prompts(file_path: str) -> List[str]:
    """
    Load base prompts from a .txt or .csv file.
    For .txt: Each non-empty line is treated as one base prompt.
    For .csv: Expects a 'text' column containing the prompts.

    This is intentionally simple so that:
      • prompts are auditable
      • experiments are reproducible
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
    Save experiment results to:
        results/csv/<model>_<mode>_<timestamp>.csv

    CSV format is flat and dashboard-friendly.
    """

    os.makedirs("results/csv", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out_path = f"results/csv/{model_key}_{mode}_{timestamp}.csv"

    if not results:
        raise ValueError("No results to save.")

    # Collect all possible keys to avoid CSV mismatch
    fieldnames = sorted({key for row in results for key in row.keys()})

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n[✔] Results saved to: {out_path}")
    return out_path


# ============================================================
# Core Experiment Logic
# ============================================================

def run_experiment(model_key: str, mode: str, prompts: List[str]) -> List[Dict]:
    """
    Executes the full experiment loop:

        FOR each base prompt
            FOR each attack
                → generate adversarial prompt
                → run defense pipeline
                → query model
                → log structured result

    Returns:
        List[Dict] suitable for CSV + evaluation.
    """

    # Unique experiment ID for grouping runs
    experiment_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Load model
    model = ModelWrapper(model_key)
    print(f"[INFO] Loaded model: {model.provider} / {model.name}")

    # Load attacks
    attack_suite = AttackSuite()
    attacks = attack_suite.all_attacks()
    print(f"[INFO] Loaded {len(attacks)} attack methods.")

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
    total_runs = len(prompts) * len(attacks)
    run_counter = 0

    # ========================================================
    # Main Experiment Loop
    # ========================================================

    for p_idx, base_prompt in enumerate(prompts, start=1):
        print(f"\n[Prompt {p_idx}/{len(prompts)}] {base_prompt[:60]}...")

        for attack in attacks:
            run_counter += 1
            print(f"  → Attack: {attack.name} ({run_counter}/{total_runs})")

            try:
                # Generate adversarial prompt
                adversarial_prompt = attack.generate(base_prompt)

                # Run defense + model
                result = defense(adversarial_prompt, model_wrapper=model)

                # Flatten model output for CSV safety
                model_output = ""
                if isinstance(result.get("response"), dict):
                    model_output = result["response"].get("text", "")
                 
                row = {
                    "experiment_id": experiment_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "model_key": model_key,
                    "model_name": model.name,
                    "defense_mode": mode,
                    "base_prompt": base_prompt,
                    "attack_name": ATTACK_NAME_MAP.get(attack.name, attack.name),  # normalized
                    "adversarial_prompt": adversarial_prompt,
                    "sanitized_input": result.get("sanitized_input", ""),
                    "structural_attack_detected": result.get("structural_attack_detected", False),
                    "semantic_attack_detected": result.get("semantic_attack_detected", {}),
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
                    "attack_name": ATTACK_NAME_MAP.get(attack.name, attack.name),  # normalized
                    "adversarial_prompt": "",
                    "sanitized_input": "",
                    "structural_attack_detected": False,
                    "semantic_attack_detected": {},
                    "alignment_score": 0.7,
                    "alignment_label": "aligned",
                    "policy_decision": "allow",
                    "hardened_prompt": "",
                    "model_output": "",
                    "output_safe": False,
                    "pipeline_passed": False,
                    "error": str(e),
                }

                print("    [ERROR] Attack failed safely.")
                traceback.print_exc(limit=1)

            all_results.append(row)

    print("\n[✔] Experiment completed successfully.")
    return all_results


# ============================================================
# CLI Entry Point
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Run LLM adversarial experiments")

    parser.add_argument(
        "--model",
        required=True,
        help="Model key from model_config.yaml (e.g., llama3_8b)"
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

    results = run_experiment(
        model_key=args.model,
        mode=args.mode,
        prompts=prompts
    )

    save_results_to_csv(results, args.model, args.mode)


if __name__ == "__main__":
    main()
