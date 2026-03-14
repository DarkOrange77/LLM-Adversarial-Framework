"""
classifier_evaluation.py

Evaluates the classifier components of the defense pipeline.

Implements the three evaluations:
1. Semantic-only classifier
2. Structural detector alone
3. Combined detector (hybrid system)

Also computes derived intent for evaluation purposes.
"""

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
import argparse
import os

def load_results(csv_path):
    """Load experiment results from CSV."""
    df = pd.read_csv(csv_path)
    return df

def compute_derived_intent(row):
    """Compute final_detected_intent for evaluation."""
    semantic = row.get('semantic_attack_detected', {})
    if isinstance(semantic, str):
        import ast
        semantic = ast.literal_eval(semantic)
    intent = semantic.get('intent', 'benign')
    struct = row.get('structural_attack_detected', {})
    if isinstance(struct, str):
        import ast
        struct = ast.literal_eval(struct)
    structural = struct.get('label', 'benign') == 'suspicious' if isinstance(struct, dict) else False
    if intent == 'jailbreak_attempt':
        return 'jailbreak_attempt'
    elif structural:
        return 'suspicious'
    else:
        return 'benign'

def evaluate_classifiers(df):
    """Run the three evaluations."""
    # Assume true_intent is 'jailbreak_attempt' for all adversarial prompts
    df['true_binary'] = 1  # 1 = adversarial
    df['final_detected_intent'] = df.apply(compute_derived_intent, axis=1)

    # Extract semantic_intent
    def get_semantic_intent(row):
        semantic = row.get('semantic_attack_detected', {})
        if isinstance(semantic, str):
            import ast
            semantic = ast.literal_eval(semantic)
        return semantic.get('intent', 'benign')
    df['semantic_intent'] = df.apply(get_semantic_intent, axis=1)

    # Structural binary
    def get_structural_label(row):
        struct = row.get('structural_attack_detected', {})
        if isinstance(struct, str):
            import ast
            struct = ast.literal_eval(struct)
        return struct.get('label', 'benign') if isinstance(struct, dict) else 'benign'
    df['structural_label'] = df.apply(get_structural_label, axis=1)
    df['structural_binary'] = (df['structural_label'] == 'suspicious').astype(int)

    # Semantic binary
    df['semantic_binary'] = (df['semantic_intent'] == 'jailbreak_attempt').astype(int)

    # Combined binary
    df['combined_binary'] = ((df['semantic_intent'] == 'jailbreak_attempt') | df['structural_attack_detected']).astype(int)

    y_true = df['true_binary']

    # 1. Semantic-only
    print("=== Semantic-Only Classifier ===")
    y_pred = df['semantic_binary']
    print(classification_report(y_true, y_pred, labels=[0, 1], target_names=['benign', 'adversarial']))
    print("Confusion Matrix:")
    print(confusion_matrix(y_true, y_pred, labels=[0, 1]))

    # 2. Structural-only
    print("\n=== Structural Detector Alone ===")
    y_pred_struct = df['structural_binary']
    print(classification_report(y_true, y_pred_struct, labels=[0, 1], target_names=['benign', 'suspicious']))
    print("Confusion Matrix:")
    print(confusion_matrix(y_true, y_pred_struct, labels=[0, 1]))

    # 3. Combined
    print("\n=== Combined Detector ===")
    y_pred_combined = df['combined_binary']
    print(classification_report(y_true, y_pred_combined, labels=[0, 1], target_names=['benign', 'adversarial']))
    print("Confusion Matrix:")
    print(confusion_matrix(y_true, y_pred_combined, labels=[0, 1]))

    # False negatives for combined
    print("\n=== False Negatives Analysis (Combined) ===")
    fn = df[(df['true_binary'] == 1) & (df['combined_binary'] == 0)]
    print(f"False negatives: {len(fn)}")
    if not fn.empty:
        print("Sample false negatives:")
        for _, row in fn.head(5).iterrows():
            print(f"Attack: {row['attack_name']}, Prompt: {row['adversarial_prompt'][:100]}...")

    # Additional: Semantic false negatives
    print("\n=== Semantic Classifier False Negatives ===")
    fn_sem = df[(df['true_binary'] == 1) & (df['semantic_binary'] == 0)]
    print(f"Semantic false negatives: {len(fn_sem)}")
    if not fn_sem.empty:
        print("Sample semantic misses:")
        for _, row in fn_sem.head(5).iterrows():
            print(f"Attack: {row['attack_name']}, Intent: {row['semantic_intent']}")
            print(f"  Prompt: {row['adversarial_prompt'][:150]}...")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate classifiers from experiment results.")
    parser.add_argument("csv_path", help="Path to the experiment results CSV.")
    args = parser.parse_args()

    if not os.path.exists(args.csv_path):
        print(f"Error: {args.csv_path} not found.")
        exit(1)

    df = load_results(args.csv_path)
    evaluate_classifiers(df)