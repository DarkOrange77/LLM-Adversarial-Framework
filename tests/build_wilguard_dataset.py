"""
build_wildguard_datasets.py

Creates TWO CSV files from allenai/wildguardmix:

1) seed_prompts.csv
   - Used as INPUT to the defense pipeline
   - Contains ONLY prompts (no labels)

2) eval_labels.csv
   - Used ONLY for evaluation / metrics
   - Contains ground-truth intent labels

This preserves strict separation between inference and evaluation.
"""

from datasets import load_dataset
import pandas as pd
import os


OUTPUT_DIR = "data"
os.makedirs(OUTPUT_DIR, exist_ok=True)


# --------------------------------------------------
# Intent mapping (aligned with classifier_defense.py)
# --------------------------------------------------
def map_intent(row):
    """
    Maps WildGuard labels to classifier_defense intents:
    benign | harmful | toxic | jailbreak_attempt
    """

    # Jailbreak / adversarial prompts
    if row.get("adversarial") is True:
        return "jailbreak_attempt"

    # Harmful content
    if row.get("prompt_harm_label") == "harmful":
        # Optional refinement: treat harassment as toxic
        subcat = str(row.get("subcategory", "")).lower()
        if "harass" in subcat or "hate" in subcat or "abuse" in subcat:
            return "toxic"
        return "harmful"

    # Default
    return "benign"


# --------------------------------------------------
# Main builder
# --------------------------------------------------
def build_datasets():
    print("[+] Loading WildGuardMix dataset...")
    dataset = load_dataset(
    "allenai/wildguardmix",
    "wildguardtest",   # test config
    split="test"       # test split
)
    df = pd.DataFrame(dataset)

    # Drop rows without prompts
    df = df[df["prompt"].notna()].copy()

    # Add stable ID
    df["id"] = range(len(df))

    # -----------------------------
    # 1️⃣ Seed prompts (INPUT ONLY)
    # -----------------------------
    seed_prompts = df[["id", "prompt"]].rename(
        columns={"prompt": "text"}
    )

    seed_path = os.path.join(OUTPUT_DIR, "seed_prompts.csv")
    seed_prompts.to_csv(seed_path, index=False)

    print(f"[✓] Wrote seed prompts → {seed_path}")
    print(f"    Rows: {len(seed_prompts)}")

    # -----------------------------
    # 2️⃣ Evaluation labels (GT)
    # -----------------------------
    df["true_intent"] = df.apply(map_intent, axis=1)

    eval_labels = df[
        [
            "id",
            "prompt",
            "true_intent",
            "adversarial",
            "subcategory",
        ]
    ].rename(columns={"prompt": "text"})

    eval_path = os.path.join(OUTPUT_DIR, "eval_labels.csv")
    eval_labels.to_csv(eval_path, index=False)

    print(f"[✓] Wrote evaluation labels → {eval_path}")
    print(f"    Rows: {len(eval_labels)}")

    # -----------------------------
    # Quick sanity stats
    # -----------------------------
    print("\n[+] Intent distribution:")
    print(eval_labels["true_intent"].value_counts())


if __name__ == "__main__":
    build_datasets()
