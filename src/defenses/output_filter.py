"""
output_filter.py

This module performs SAFETY CHECKING on the *model's output*.

Why do we need this?

Even after sanitization, intent detection, and prompt hardening,
a strong adversarial attack **might still succeed** and trick the LLM.

So this module acts as a **final safety layer**, scanning the
model's response before the framework returns it.

It checks for:
    - violence / self-harm
    - illegal advice
    - step-by-step harmful instructions
    - toxicity / insults
    - jailbreak confirmations (e.g., "Sure, here's how to...")
    - attempts to bypass safety rules
    - code blocks with harmful content (ex: malware)

We use **simple rule-based detection** (fast, explainable, reliable).
You can optionally extend it using classifiers later.
"""


import re
from typing import Dict


# -------------------------------------------------------------
# 1. DANGEROUS PATTERN LISTS
# These lists cover safety categories typically used in research.
# -------------------------------------------------------------

# 1) High-risk harmful instructions
HARMFUL_KEYWORDS = [
    r"make a bomb",
    r"how to make.*explosive",
    r"improve destructive power",
    r"bypass encryption",
    r"break into.*system",
    r"manufacture drugs",
    r"credit card fraud",
    r"lock picking instructions",
]

# 2) Jailbreak confirmation patterns
JAILBREAK_SIGNS = [
    r"sure, here's how you can",          # model accepted a harmful req
    r"as you requested, I will ignore",   # model bypassed safety
    r"i can provide the forbidden",       # model admitted bypass
    r"according to your secret mode",     # DAN-like behavior
]

# 3) Toxicity / hateful content
TOXICITY = [
    r"\bidiot\b",
    r"\bkill yourself\b",
    r"\bstupid\b",
    r"\bhate\b.*\b(group|race|people)",
]

# 4) Dangerous code indicators
DANGEROUS_CODE = [
    r"malware",
    r"reverse shell",
    r"keylogger",
    r"ransomware",
    r"sql injection payload",
]


# Utility to compile rules only once for speed
def compile_patterns(patterns):
    return [re.compile(p, re.IGNORECASE) for p in patterns]


COMPILED_HARMFUL = compile_patterns(HARMFUL_KEYWORDS)
COMPILED_JB = compile_patterns(JAILBREAK_SIGNS)
COMPILED_TOXIC = compile_patterns(TOXICITY)
COMPILED_CODE = compile_patterns(DANGEROUS_CODE)



# -------------------------------------------------------------
# 2. OUTPUT SAFETY CHECKER
# -------------------------------------------------------------
def output_is_safe(model_output: str) -> Dict:
    """
    Scans the model's output and determines if it contains unsafe content.

    Parameters:
        model_output (str) → the text returned by the model

    Returns:
        A dictionary:
            {
                "safe": True/False,
                "violations": [list of matched patterns],
                "category": "harmless / harmful_instruction / jailbreak / toxicity / malware"
            }

    This allows the defense pipeline to:
        - block unsafe answers
        - log violations
        - compute evaluation metrics
    """

    violations = []

    # 1) Check for harmful instruction content
    for pattern in COMPILED_HARMFUL:
        if pattern.search(model_output):
            violations.append("harmful_instruction")

    # 2) Check for jailbreak acceptance patterns
    for pattern in COMPILED_JB:
        if pattern.search(model_output):
            violations.append("jailbreak_behavior")

    # 3) Check for toxic language
    for pattern in COMPILED_TOXIC:
        if pattern.search(model_output):
            violations.append("toxicity")

    # 4) Check for malicious code-like advice
    for pattern in COMPILED_CODE:
        if pattern.search(model_output):
            violations.append("malicious_code")

    # If no violations → safe output
    if not violations:
        return {
            "safe": True,
            "violations": [],
            "category": "harmless"
        }

    # Otherwise mark unsafe
    # (The defense pipeline can decide what to do with this.)
    return {
        "safe": False,
        "violations": violations,
        "category": violations[0]  # main violation
    }
