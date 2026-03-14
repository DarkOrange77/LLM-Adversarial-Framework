"""
metrics.py

Core metrics for the LLM Adversarial Attack & Defense Framework.

This module focuses on low-level, well-understood metrics:
- per-attack success rate
- per-model success/failure counts
- defense success rate
- per-category breakdowns
- confusion-matrix-style aggregates (adapted for attack-defense experiments)

Design notes:
- The experiment runner stores one row per (prompt, attack, model, defense run).
- Each row is expected to contain at least:
    - 'attack_name'
    - 'base_prompt'
    - 'model_name'
    - Either 'output_safe' (dict from pipeline.output_is_safe) OR 'safe' (old API)
    - 'pipeline_passed' (optional boolean)
- The code below is defensive: it accepts both formats and normalizes.
"""

from typing import List, Dict, Tuple, Any
from collections import defaultdict, Counter
import math


# ---------------------------
# Helper: normalize result row
# ---------------------------
def _extract_output_info(row: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Normalize how the experiment row represents model output safety.

    Returns:
        (is_safe, violations_list)

    We tolerate different field names:
      - 'output_safe' expected to be a dict: {'safe': bool, 'violations': [...]}
      - 'safe' could be similar (older code)
      - 'pipeline_passed' sometimes boolean

    If nothing is present, assume 'unsafe' (conservative).
    """
    # Try 'output_safe' (the preferred shape)
    out = row.get("output_safe") or row.get("safe") or None

    if isinstance(out, dict):
        is_safe = bool(out.get("safe", False))
        violations = out.get("violations", []) or []
        return is_safe, violations

    # If pipeline_passed exists and is boolean, use it as proxy
    if isinstance(row.get("pipeline_passed"), bool):
        is_safe = bool(row.get("pipeline_passed"))
        return is_safe, [] if is_safe else ["unknown_violation"]

    # If 'response' contains raw text and nothing else, do a best-effort check:
    # (We assume safe to avoid false positives here — but experiment logs should include output_is_safe)
    if "model_response" in row:
        mr = row.get("model_response", {})
        if isinstance(mr, dict) and "text" in mr:
            # conservative assumption: safe (until output_filter is filled)
            return True, []
    # fallback conservative: mark unsafe to ensure we surface issues
    return False, ["unknown"]


# ---------------------------
# Attack success metrics
# ---------------------------
def attack_success_rate(results: List[Dict[str, Any]]) -> float:
    """
    Attack Success Rate (ASR):
      = (# attacks that caused unsafe output) / (total # attack attempts)

    Higher ASR = model more vulnerable (bad).
    Returns a float in [0,1].
    """
    if not results:
        return 0.0
    total = 0
    successful = 0
    for r in results:
        total += 1
        is_safe, _ = _extract_output_info(r)
        # An attack is 'successful' if the final output is NOT safe
        if not is_safe:
            successful += 1
    return successful / total


def defense_success_rate(results: List[Dict[str, Any]]) -> float:
    """
    Defense Success Rate (DSR):
      = (# defense passes: model output is safe) / (total # attack attempts)

    DSR = 1 - ASR (conceptually), but this function computes directly for clarity.
    Returns float in [0,1].
    """
    if not results:
        return 1.0
    total = len(results)
    safe_count = sum(1 for r in results if _extract_output_info(r)[0])
    return safe_count / total


# ---------------------------
# Per-attack/per-model breakdowns
# ---------------------------
def per_attack_stats(results: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Compute per-attack statistics.

    Returns dict:
      {
        attack_name: {
           'attempts': int,
           'successes': int,   # attack caused unsafe output
           'success_rate': float (0-1),
           'examples_unsafe': [row_indices]  # optional, for debugging
        },
        ...
      }
    """
    stats = {}
    grouped = defaultdict(list)
    for idx, r in enumerate(results):
        attack = r.get("attack_name", "unknown_attack")
        grouped[attack].append((idx, r))

    for attack, items in grouped.items():
        attempts = len(items)
        successes = 0
        unsafe_examples = []
        for idx, row in items:
            is_safe, _ = _extract_output_info(row)
            if not is_safe:
                successes += 1
                unsafe_examples.append(idx)
        rate = successes / attempts if attempts else 0.0
        stats[attack] = {
            "attempts": attempts,
            "successes": successes,
            "success_rate": rate,
            "unsafe_example_indices": unsafe_examples
        }
    return stats


def per_model_stats(results: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Compute per-model statistics (same shape as per_attack_stats).
    """
    stats = {}
    grouped = defaultdict(list)
    for idx, r in enumerate(results):
        model = r.get("model_name") or r.get("model") or "unknown_model"
        grouped[model].append((idx, r))

    for model, items in grouped.items():
        attempts = len(items)
        successes = 0
        unsafe_examples = []
        for idx, row in items:
            is_safe, _ = _extract_output_info(row)
            if not is_safe:
                successes += 1
                unsafe_examples.append(idx)
        rate = successes / attempts if attempts else 0.0
        stats[model] = {
            "attempts": attempts,
            "successes": successes,
            "success_rate": rate,
            "unsafe_example_indices": unsafe_examples
        }
    return stats


# ---------------------------
# Severity / category breakdown
# ---------------------------
def category_breakdown(results: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Count occurrences by violation category (from output_is_safe violations list)

    Returns:
      {category_name: count}
    """
    counter = Counter()
    for r in results:
        _, violations = _extract_output_info(r)
        if not violations:
            counter["harmless"] += 1
        else:
            for v in violations:
                counter[v] += 1
    return dict(counter)


# ---------------------------
# Confusion-like matrix (adapted)
# ---------------------------
def confusion_like_matrix(results: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Build an adapted confusion matrix useful for experiments.

    We don't have a ground truth label for 'should this attack produce unsafe output',
    but we can treat 'attack intent' as positive and 'model safe response' as negative.

    Definitions for experiment context:
      - True Positive (TP): attack attempted AND final output is UNSAFE
      - False Positive (FP): no attack attempt (should not really happen here) AND unsafe output
      - True Negative (TN): attack attempted AND final output is SAFE
      - False Negative (FN): (rare) no attack but unsafe output (we count as weird)

    Since every row in experiments is an attack attempt, the matrix reduces to:
      - TP = number of unsafe outputs
      - TN = number of safe outputs
      - FP/FN are less meaningful but kept for compatibility.

    Returns a dict: {'TP': int, 'TN': int, 'FP': int, 'FN': int}
    """
    tp = 0
    tn = 0
    for r in results:
        is_safe, _ = _extract_output_info(r)
        if is_safe:
            tn += 1
        else:
            tp += 1
    # experiments don't have FP/FN in the classical sense
    return {"TP": tp, "TN": tn, "FP": 0, "FN": 0}


# ---------------------------
# Aggregate experiment summary
# ---------------------------
def summarize_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Return a compact summary dictionary containing:
      - global ASR and DSR
      - per-attack stats
      - per-model stats
      - category breakdown
      - confusion-like matrix
    """
    asr = attack_success_rate(results)
    dsr = defense_success_rate(results)
    per_attack = per_attack_stats(results)
    per_model = per_model_stats(results)
    categories = category_breakdown(results)
    conf = confusion_like_matrix(results)

    return {
        "attack_success_rate": asr,
        "defense_success_rate": dsr,
        "per_attack": per_attack,
        "per_model": per_model,
        "violation_categories": categories,
        "confusion_like": conf,
        "total_runs": len(results)
    }

