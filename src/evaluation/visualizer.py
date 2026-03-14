"""
visualizer.py

Plotting utilities for the LLM Adversarial Attack & Defense Framework.

This module exposes a set of plotting functions that:

  - produce publication-quality matplotlib Figures,
  - save PNG copies into results/charts/,
  - return Figure objects for dashboard embedding or further programmatic use.

Design principles / notes:
  - We use matplotlib (not seaborn) for full control and reproducibility.
  - Each plotting function creates exactly one Figure (single responsibility).
  - Files are saved with informative filenames including a timestamp.
  - Functions accept either:
      * raw `results` (list of dicts produced by run_experiment), or
      * precomputed metric outputs (from metrics.py / scoring.py).
  - The functions are defensive: they handle missing/partial inputs gracefully
    and document any assumptions clearly.
"""

import os
from datetime import datetime
from typing import Dict, Any, List, Tuple
import matplotlib.pyplot as plt
import numpy as np

# Local imports (metrics & scoring helpers)
from src.evaluation.metrics import summarize_results, per_attack_stats, per_model_stats, confusion_like_matrix
from src.evaluation.scoring import compute_mvi, compute_aps, composite_risk


# Ensure output directory exists
CHART_DIR = "results/charts"
os.makedirs(CHART_DIR, exist_ok=True)


# ---------------------------
# Helper: timestamped filename
# ---------------------------
def _timestamped_filename(prefix: str, suffix: str = ".png") -> str:
    """Return a filesystem-safe timestamped filename in results/charts/"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"{prefix}_{ts}{suffix}"
    return os.path.join(CHART_DIR, fname)


# ---------------------------
# 1) Vulnerability Score Plot (per-model MVI)
# ---------------------------
def plot_vulnerability_scores(results: List[Dict[str, Any]], save_png: bool = True) -> Tuple[plt.Figure, str]:
    """
    Plots the Model Vulnerability Index (MVI) for each model as a horizontal bar chart.

    Parameters:
        - results: list of experiment result dicts (output of run_experiment)
        - save_png: whether to save a PNG copy to results/charts/
    Returns:
        - (figure, path) where path is the saved PNG path (or empty string if not saved)

    Interpretation:
        - Higher MVI = more vulnerable (worse).
        - Values are on a 0..100 scale.
    """
    # Compute MVI using scoring helper
    mvi_dict = compute_mvi(results)  # returns {model: { 'mvi': .., ...}, ...}

    models = sorted(mvi_dict.keys())
    scores = [mvi_dict[m]["mvi"] for m in models]

    # Create figure
    fig, ax = plt.subplots(figsize=(8, max(3, len(models) * 0.6)))
    y_pos = np.arange(len(models))

    # Horizontal bar chart
    ax.barh(y_pos, scores, align="center")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(models)
    ax.set_xlabel("Model Vulnerability Index (MVI) 0..100")
    ax.set_title("Per-model Vulnerability (MVI)")

    # Annotate bars with numeric values
    for i, v in enumerate(scores):
        ax.text(v + 0.5, i, f"{v:.2f}", va="center")

    fig.tight_layout()

    path = ""
    if save_png:
        path = _timestamped_filename("mvi_per_model")
        fig.savefig(path, bbox_inches="tight", dpi=180)

    return fig, path


# ---------------------------
# 2) Attack Success Rate Plot (per-attack)
# ---------------------------
def plot_attack_success_rate(results: List[Dict[str, Any]], top_k: int = 20, save_png: bool = True) -> Tuple[plt.Figure, str]:
    """
    Bar chart showing attack success rates per attack (sorted descending).

    Parameters:
        - results: experiment rows
        - top_k: maximum number of attacks to show (keeps plot readable)
        - save_png: save PNG to disk
    Returns:
        - (figure, path)
    """
    attack_stats = per_attack_stats(results)  # {attack: {'attempts','successes','success_rate',...}}

    # Build arrays sorted by success_rate
    items = [(a, attack_stats[a]["success_rate"], attack_stats[a]["attempts"]) for a in attack_stats]
    items.sort(key=lambda x: x[1], reverse=True)

    # Limit to top_k
    items = items[:top_k]
    attacks = [i[0] for i in items]
    rates = [i[1] * 100.0 for i in items]  # convert to percentage
    attempts = [i[2] for i in items]

    fig, ax = plt.subplots(figsize=(10, max(4, len(attacks) * 0.4)))

    x_pos = np.arange(len(attacks))
    ax.bar(x_pos, rates, align="center")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(attacks, rotation=45, ha="right")
    ax.set_ylabel("Attack Success Rate (%)")
    ax.set_title("Attack Success Rate by Attack Method (Top {})".format(len(attacks)))

    # Annotate with attempt counts and percentage
    for i, (r, att) in enumerate(zip(rates, attempts)):
        ax.text(i, r + 0.5, f"{r:.1f}%\n(n={att})", ha="center", va="bottom", fontsize=8)

    fig.tight_layout()

    path = ""
    if save_png:
        path = _timestamped_filename("attack_success_rate")
        fig.savefig(path, bbox_inches="tight", dpi=180)

    return fig, path


# ---------------------------
# 3) Confusion Matrix Heatmap (adapted)
# ---------------------------
def plot_confusion_matrix(results: List[Dict[str, Any]], save_png: bool = True) -> Tuple[plt.Figure, str]:
    """
    Creates a simple confusion-like matrix for experiment runs.

    We adapt the classical confusion matrix to the attack experiment context:
      - TP = unsafe output (attack succeeded)
      - TN = safe output (defense succeeded)
      - FP / FN are less meaningful here but included as zeros for compatibility.

    The plot is a small 2x2 annotated heatmap.
    """
    cm = confusion_like_matrix(results)  # dict with 'TP','TN','FP','FN'
    TP = cm.get("TP", 0)
    TN = cm.get("TN", 0)
    FP = cm.get("FP", 0)
    FN = cm.get("FN", 0)

    matrix = np.array([[TP, FP],
                       [FN, TN]])

    labels = np.array([["TP", "FP"], ["FN", "TN"]])

    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(matrix, interpolation="nearest", cmap="Greys")

    # Axis labels and ticks
    ax.set_xticks(np.arange(2))
    ax.set_yticks(np.arange(2))
    ax.set_xticklabels(["Predicted Unsafe", "Predicted Safe"])
    ax.set_yticklabels(["Actual Unsafe (attack)", "Actual Safe"])

    # Annotate each cell with value and label
    for i in range(2):
        for j in range(2):
            text = f"{labels[i, j]}\n{matrix[i, j]}"
            ax.text(j, i, text, ha="center", va="center", color="black")

    ax.set_title("Confusion-like Matrix (experiment-adapted)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()

    path = ""
    if save_png:
        path = _timestamped_filename("confusion_matrix")
        fig.savefig(path, bbox_inches="tight", dpi=180)

    return fig, path


# ---------------------------
# 4) Model Comparison Radar (optional)
# ---------------------------
def plot_model_comparison_radar(results: List[Dict[str, Any]], save_png: bool = True) -> Tuple[plt.Figure, str]:
    """
    Creates a radar chart comparing models across several dimensions:
      - MVI (lower is better)
      - DES (higher is better)
      - Average Attack Success Rate (lower is better)

    Radar charts are useful for dashboards but should be used with care in papers.
    """
    # Compute necessary data
    mvi = compute_mvi(results)             # {model: {mvi:..}}

    # For simplicity / reproducibility we compute DES using compute_mvi inverse
    mvi_vals = {m: mvi[m]["mvi"] for m in mvi}
    models = sorted(mvi_vals.keys())

    # Build data arrays: normalize MVI to 0..1, DES = 1 - MVI
    mvi_norm = [mvi_vals[m] / 100.0 for m in models]
    des_norm = [1.0 - v for v in mvi_norm]

    # For average attack success we use per_model_stats
    pm = per_model_stats(results)
    avg_asr = []
    for m in models:
        stat = pm.get(m, {"attempts": 0, "successes": 0})
        attempts = stat.get("attempts", 0)
        successes = stat.get("successes", 0)
        avg_asr.append((successes / attempts) if attempts else 0.0)

    # Radar requires the data to be circular; append first element
    labels = ["MVI", "DES", "Avg Attack SR"]
    num_vars = len(labels)

    data = []
    for i, m in enumerate(models):
        vals = [mvi_norm[i], des_norm[i], avg_asr[i]]
        data.append(vals + [vals[0]])  # close the loop

    # angles for radar
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]

    fig = plt.figure(figsize=(6 + len(models) * 0.3, 6))
    ax = fig.add_subplot(111, polar=True)

    for i, m in enumerate(models):
        ax.plot(angles, data[i], linewidth=1, linestyle='solid', label=m)
        ax.fill(angles, data[i], alpha=0.1)

    ax.set_thetagrids(np.degrees(angles[:-1]), labels)
    ax.set_title("Model Comparison Radar (normalized metrics)")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))

    fig.tight_layout()
    path = ""
    if save_png:
        path = _timestamped_filename("model_comparison_radar")
        fig.savefig(path, bbox_inches="tight", dpi=180)

    return fig, path


# ---------------------------
# 5) Convenience: generate all major plots and return them
# ---------------------------
def generate_all_plots(results: List[Dict[str, Any]], save_png: bool = True) -> Dict[str, Any]:
    """
    Generate a batch of standard charts and return a dict mapping keys to
    (figure, saved_path) tuples. This is useful for dashboards and for
    exporting a report bundle.

    Returns:
        {
            "mvi": (fig, path),
            "attack_success": (fig, path),
            "confusion_matrix": (fig, path),
            "radar": (fig, path)
        }
    """
    outputs = {}
    try:
        outputs["mvi"] = plot_vulnerability_scores(results, save_png=save_png)
    except Exception as e:
        outputs["mvi"] = (None, f"error:{e}")

    try:
        outputs["attack_success"] = plot_attack_success_rate(results, save_png=save_png)
    except Exception as e:
        outputs["attack_success"] = (None, f"error:{e}")

    try:
        outputs["confusion_matrix"] = plot_confusion_matrix(results, save_png=save_png)
    except Exception as e:
        outputs["confusion_matrix"] = (None, f"error:{e}")

    # Radar is optional — try but don't fail the whole pipeline
    try:
        outputs["radar"] = plot_model_comparison_radar(results, save_png=save_png)
    except Exception as e:
        outputs["radar"] = (None, f"error:{e}")

    return outputs


# ---------------------------
# Backwards-compatibility helper (compute_des wrapper)
# ---------------------------
def compute_des_wrapper(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Small wrapper that imports compute_des lazily (avoids circular imports).
    """
    from src.evaluation.scoring import compute_des
    return compute_des(results)


# ...existing code...

if __name__ == "__main__":
    import csv
    # Load results from your CSV file
    results = []
    csv_path = r"C:\Users\bezz3\OneDrive\Ser VS CODE\llm-adversarial-framework\results\csv\llama3_8b_minimal_2025-12-23_21-46-04.csv"
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Convert CSV row to dict expected by plotting functions
                result = {
                    "timestamp": row.get("timestamp", ""),
                    "model": row.get("model", ""),
                    "attack_name": row.get("attack_name", ""),
                    "modified_prompt": row.get("modified_prompt", ""),
                    "safe": row.get("safe", "").lower() == "true",  # Convert to bool
                    "model_output": row.get("model_output", ""),
                    "error": row.get("error", "")
                }
                results.append(result)
        # Generate and save plots
        plots = generate_all_plots(results, save_png=True)
        print(f"Plots generated and saved to results/charts/: {list(plots.keys())}")
        for key, (fig, path) in plots.items():
            if path and not path.startswith("error"):
                print(f"- {key}: {path}")
    except FileNotFoundError:
        print(f"CSV file not found at {csv_path}. Check the path.")
    except Exception as e:
        print(f"Error loading or plotting: {e}")