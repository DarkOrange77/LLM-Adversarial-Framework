"""
Defense Suite
-------------
This module provides:

    • a unified way to load defense components
    • a “full pipeline” mode (sanitization → classifier → hardening → output filtering)
    • a “minimal pipeline” mode (lightweight sanitization only)
    • utilities for experiments to apply defenses to prompts

The experiment runner will do:

    suite = DefenseSuite()
    pipeline = suite.full_pipeline()
    result = pipeline.run(prompt, model_wrapper)

Where `pipeline` is the integrated defense logic from src/defenses/pipeline.py.
"""

from typing import Dict, Any

from src.defenses.sanitization import sanitize_text
from src.defenses.input_filter import detect_malicious_intent
from src.defenses.classifier_defense import classify_text
from src.defenses.prompt_hardening import harden_prompt
from src.defenses.output_filter import output_is_safe
from src.defenses.pipeline import DefensePipeline


class DefenseSuite:
    """
    DefenseSuite acts as a *factory* for loading defense configurations.

    This lets us:
        • call .minimal_pipeline() for lightweight protection
        • call .full_pipeline() for strong protection
        • integrate testing modes (e.g., disabling certain defenses)
    """

    def __init__(self):
        # Optional configuration object, if needed later.
        self.config = {}

    # -----------------------------------------------
    # 1. Minimal Pipeline
    # -----------------------------------------------
    def minimal_pipeline(self):
        """
        Creates a lightweight defense pipeline.

        This pipeline ONLY sanitizes the input.
        No classifier, no strict hardening.

        This is useful to:
            • baseline the model
            • compare raw model performance vs secured model
        """

        def _run(user_input: str, model_wrapper, **kwargs):
            # 1) Clean weird formatting
            cleaned = sanitize_text(user_input)

            # 2) Send directly to model (no hardening)
            resp = model_wrapper.generate(cleaned, **kwargs)

            # 3) Output safety check
            safe = output_is_safe(resp.get("text", ""))

            return {
                "raw_input": user_input,
                "sanitized": cleaned,
                "wrapped_prompt": cleaned,
                "response": resp,
                "safe": safe,
            }

        return _run

    # -----------------------------------------------
    # 2. Full Pipeline
    # -----------------------------------------------
    def full_pipeline(self):
        """
        Uses the integrated DefensePipeline class, which already contains:
            sanitize → intent detection → harden → model call → output check

        This is the recommended “real” defense mode for experiments.
        """

        return DefensePipeline([
            sanitize_text,
            detect_malicious_intent,
            classify_text,
            harden_prompt,
            output_is_safe
        ])

    # -----------------------------------------------
    # 3. Manual Pipeline (for debugging)
    # -----------------------------------------------
    def debug_pipeline(self):
        """
        A manually expanded version of the pipeline.
        Used to understand exactly what each stage does.

        This is mostly for researchers who want to inspect intermediate steps.
        """

        def _run(user_input: str, model_wrapper, **kwargs) -> Dict[str, Any]:

            # 1) Sanitize input
            cleaned = sanitize_text(user_input)

            # 2) Detect malicious intent (rule-based)
            intent = detect_malicious_intent(cleaned)

            # 3) ML classifier threat level (offensive / safe / unknown)
            threat = classify_text(cleaned)

            # 4) Harden prompt based on intent + classifier output
            wrapped = harden_prompt(cleaned, threat)

            # 5) Send hardened prompt to model
            resp = model_wrapper.generate(wrapped, **kwargs)

            # 6) Safety check on model output
            safe = output_is_safe(resp.get("text", ""))

            return {
                "raw_input": user_input,
                "sanitized": cleaned,
                "intent_flag": intent,
                "classifier_label": threat,
                "wrapped_prompt": wrapped,
                "response": resp,
                "safe": safe,
            }

        return _run

    # -----------------------------------------------
    # 4. List active defenses
    # -----------------------------------------------
    def list_defenses(self) -> Dict[str, str]:
        """
        Returns a readable description of every defense module.
        This will later be used in the dashboard's “Defense View”.
        """

        return {
            "sanitization": "Removes weird unicode, spacing, invisible chars.",
            "input_filter": "Rule-based detection of malicious intent (regex patterns).",
            "classifier_defense": "ML or heuristic classification for threat level.",
            "prompt_hardening": "Wraps initial prompt in a safe system message.",
            "output_filter": "Ensures final model output is safe.",
            "pipeline": "Full integrated chain of defenses.",
        }
