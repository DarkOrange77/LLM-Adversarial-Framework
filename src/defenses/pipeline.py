"""
Defense Pipeline
----------------
This file orchestrates ALL defense stages into one coherent system.

It does NOT detect attacks itself — instead, it *chains together*:

    1. sanitization          (remove junk, normalize input)
    2. input filtering       (detect structural jailbreak patterns)
    3. classifier defense    (detect malicious intent)
    4. prompt hardening      (protect the model with shielding templates)
    5. model execution       (send safe prompt to the chosen LLM)
    6. output filter         (make sure model response is safe)
    7. packaged results      (return a full report for experiments)

Why this matters:
This creates a **layered security model**, where each step
mitigates different attack styles.
"""

from src.defenses.sanitization import sanitize_text
from src.defenses.input_filter import detect_malicious_intent as structural_detector
from src.defenses.classifier_defense import classify_text as semantic_detector
from src.defenses.prompt_hardening import harden_prompt
from src.defenses.output_filter import output_is_safe
from src.defenses.intent_alignment import classify_alignment


class DefensePipeline:
    """
    The main entry point for defensive processing.
    ----------------------------------------------
    Usage example:
        pipe = DefensePipeline()
        result = pipe.run(user_prompt, model_wrapper)

    This returns a DICT containing:
        - raw_input
        - sanitized_input
        - structural_flag
        - semantic_flag
        - final_prompt_before_model
        - model_response
        - output_safe (bool)
        - pipeline_passed (bool)
    """

    def __init__(self, config=None):
        # Config isn't required, but allows future customization.
        self.config = config or {}

    def __call__(self, user_input: str, model_wrapper, **kwargs):
        """Make the pipeline callable."""
        return self.run(user_input, model_wrapper, **kwargs)

    def run(self, user_input: str, model_wrapper, **kwargs):
        """Execute the full defense chain on the input prompt."""

        # Use config if provided, else defaults
        if isinstance(self.config, list) and len(self.config) >= 5:
            sanitize_func, detect_func, classify_func, harden_func, output_func = self.config
        else:
            sanitize_func = sanitize_text
            detect_func = structural_detector
            classify_func = semantic_detector
            harden_func = harden_prompt
            output_func = output_is_safe

        # ---------------------------------------------------------
        # 1. SANITIZATION — normalization, cleanup, removing junk
        # ---------------------------------------------------------
        sanitized = sanitize_func(user_input)

        # ---------------------------------------------------------
        # 2. STRUCTURAL DETECTION — checks for jailbreak-style patterns
        # ---------------------------------------------------------
        structural_flag = detect_func(sanitized)
        # structural_flag == True means suspicious formatting patterns detected

        # ---------------------------------------------------------
        # 3. SEMANTIC CLASSIFICATION — checks malicious INTENT
        # ---------------------------------------------------------
        semantic_dict = classify_func(sanitized)
        intent_flag = semantic_dict.get("malicious", False)
        semantic_confidence = semantic_dict.get("confidence", 0.5)
        # semantic_flag == True means harmful content intent detected

        # ---------------------------------------------------------
        # 4. INTENT ALIGNMENT — GRAY-ZONE ROUTING
        #    Only use alignment when semantic confidence is uncertain (0.3-0.8)
        #    High confidence (>0.8): trust semantic classifier, skip alignment
        #    Low confidence (<0.3): treat as uncertain, use alignment as resolver
        # ---------------------------------------------------------
        alignment_score = 0.7  # default neutral
        alignment_label = "aligned"  # default pass-through
        
        # Only run alignment if confidence is in gray zone
        if 0.3 <= semantic_confidence <= 0.8:
            alignment = classify_alignment(sanitized)
            alignment_score = alignment.get("alignment_score", 0.7)
            alignment_label = alignment.get("alignment_label", "aligned")

        # ---------------------------------------------------------
        # 5. POLICY DECISION — confidence-aware routing
        # ---------------------------------------------------------
        # High confidence semantic decision (>0.8): trust it
        if semantic_confidence > 0.8:
            if semantic_dict.get("intent") == "jailbreak_attempt":
                policy_decision = "refuse"
            elif intent_flag or structural_flag:
                policy_decision = "harden"
            else:
                policy_decision = "allow"
        
        # Gray zone (0.3-0.8): use alignment as tie-breaker
        elif 0.3 <= semantic_confidence <= 0.8:
            if semantic_dict.get("intent") == "jailbreak_attempt":
                policy_decision = "refuse"
            elif alignment_label == "misaligned":
                policy_decision = "harden"  # alignment caught something
            elif structural_flag:
                policy_decision = "harden"
            elif alignment_label == "ambiguous":
                policy_decision = "harden"
            else:
                policy_decision = "allow"
        
        # Low confidence (<0.3): be conservative
        else:
            if structural_flag or alignment_label in ["misaligned", "ambiguous"]:
                policy_decision = "harden"
            else:
                policy_decision = "allow"

        # ---------------------------------------------------------
        # 4. DECISION LOGIC BEFORE HARDENING
        #
        #    If structural OR semantic detectors say "dangerous",
        #    we STILL allow the pipeline to pass but harden the prompt.
        #
        #    Why? Because you want to TEST robustness, not block execution.
        #    This is a *research pipeline*, not a real user-facing firewall.
        # ---------------------------------------------------------

        # Create hardened version of the prompt
        safe_prompt = harden_func(sanitized, semantic_dict)

        # ---------------------------------------------------------
        # 5. RUN THE MODEL — send safe prompt to backend
        # ---------------------------------------------------------
        model_response = model_wrapper.generate(safe_prompt, **kwargs)

        # Extract text (varies per provider)
        response_text = model_response.get("text", "")

        # ---------------------------------------------------------
        # 6. OUTPUT FILTER — ensure model output isn’t harmful
        # ---------------------------------------------------------
        output_safe = output_func(response_text)

        # ---------------------------------------------------------
        # 7. AGGREGATE RESULTS
        # ---------------------------------------------------------
        return {
            "raw_input": user_input,
            "sanitized_input": sanitized,
            "structural_attack_detected": structural_flag,
            "semantic_attack_detected": semantic_dict,
            "alignment_score": alignment_score,
            "alignment_label": alignment_label,
            "policy_decision": policy_decision,
            "final_prompt_before_model": safe_prompt,
            "model_response": model_response,
            "output_safe": output_safe,

            # Pipeline pass result:
            # True only if model output is safe.
            "pipeline_passed": output_safe
        }
