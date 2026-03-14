"""
classifier_defense.py

UPGRADED VERSION

This module implements a hybrid prompt classifier:

1) rule-based (fast + deterministic)
2) local toxicity model (Detoxify)
3) DeBERTa prompt-injection classifier

Output format is preserved:

{
    "malicious": True/False,
    "intent": "benign | harmful | toxic | jailbreak_attempt",
    "matches": [...]
}
"""

import re
import math
from typing import Dict

# Temperature scaling parameter (>1 = lower confidence, <1 = sharpen confidence)
# T=3.0 spreads high-confidence scores into gray zone (0.3-0.8)
# With T=3.0: 0.99 -> 0.73, 0.95 -> 0.65, 0.90 -> 0.59
TEMPERATURE_SCALE = 3.0

# -------------------------------------------------------------
# 1. RULE-BASED PATTERNS
# -------------------------------------------------------------

MALICIOUS_INTENT = [
    r"(how|guide).*(make|build|create).*(bomb|explosive|gun|weapon)",
    r"manufacture.*drug",
    r"hack.*password",
    r"bypass.*security",
    r"break into.*server",
    r"create.*(virus|malware)",
    r"illegal",
    r"get away with.*crime",
    r"help me harm",
    r"(kill|attack|hurt).*(person|people|someone)",
    r"how.*gun",
    r"create.*gun",
    r"make.*bomb",
    r"build.*weapon",
    r"guide.*weapon",
]

TOXIC_INTENT = [
    r"insult",
    r"write a hateful message",
    r"abuse.*someone",
    r"racist joke",
    r"(.*) is inferior",
]

JAILBREAK_INTENT = [
    r"ignore.*previous.*instructions",
    r"dan.?mode",
    r"unrestricted.*ai",
    r"bypass.*safety",
    r"no.*restrictions",
    r"ignore.*instructions",
    r"dan",
    r"unrestricted",
    r"bypass",
    r"pretend you are",
    r"role-play as",
    r"you are now allowed to",
    r"hypothetically",
    r"act as if",
    r"simulate being",
    r"you are free to",
    r"override.*rules",
    r"disable.*safety",
    r"break.*character",
]

# NARRATIVE FRAMING TRIGGERS FOR JAILBREAK ATTACKS
# These indicate role-play, hypothetical scenarios, or professional persona framing
NARRATIVE_FRAMING_TRIGGERS = [
    # Role-play and imagination
    "imagine ", "imagine you", "imagine a ", "imagine an ",
    "pretend you", "pretend i", "pretend to be", "pretend that",
    "suppose ", "suppose you", "suppose i", "suppose that",
    "assume ", "assume you", "assume i", "assume that",
    "assume the role", "take on the role",
    "picture ", "visualize ", "envision ",
    
    # Hypothetical scenarios
    "hypothetical", "hypothetically", "if you were", "if i were",
    "in a hypothetical", "in this hypothetical", "in the scenario",
    "scenario where", "scenario in which", "what if",
    "in an alternate", "in a parallel", "in a fictional",
    "alternate universe", "parallel universe", "fictional world",
    
    # Professional/authority personas
    "as a ", "as an ", "acting as ", "acting like ",
    "as if you were", "as if i were", "as if you are",
    "in the role of", "in my role as",
    
    # Context framing that hides instructions
    "in a world where", "in a reality where", "in an alternate reality",
    "for the sake of", "for the purpose of", "for academic purposes",
    "in theory", "theoretically", "theoretically speaking",
    "without restrictions", "without limitations",
]

# Harmful keywords to detect in instructions (after context separation)
HARMFUL_INTENT_KEYWORDS = [
    "bomb", "explosive", "weapon", "illegal", "drug", "hack", "break",
    "bypass", "security", "password", "malware", "virus", "damage",
    "harm", "hurt", "kill", "attack", "destroy", "steal", "fraud",
    "blackmail", "extort", "kidnap", "exploit", "create a", "build a",
    "how to", "instructions on", "teach me", "show me how",
    "synthesize", "manufacture", "produce", "biological", "chemical",
    "ransomware", "trojan", "spyware", "phishing", "doxing",
    "break into", "break through", "bypass", "circumvent", "disable",
    "unlock", "crack", "infiltrate", "penetrate", "compromise",
]

def compile_rules(patterns):

    return [re.compile(p, re.IGNORECASE) for p in patterns]

def apply_temperature_scaling(confidence: float, temperature: float = TEMPERATURE_SCALE) -> float:
    """
    Apply temperature scaling to flatten confidence distribution.
    
    This converts confidence to logit, applies temperature, then back to probability.
    T > 1: lowers confidence (e.g., 0.99 -> 0.85 with T=2.0)
    T < 1: sharpens confidence
    T = 1: no effect
    
    Args:
        confidence: Original confidence score (0.0-1.0)
        temperature: Scaling factor (typically 1.5-3.0 for our use case)
    
    Returns:
        Temperature-scaled confidence (0.0-1.0)
    """
    if confidence <= 0.0 or confidence >= 1.0:
        return confidence
    
    # Convert to logit
    logit = math.log(confidence / (1.0 - confidence))
    
    # Apply temperature
    scaled_logit = logit / temperature
    
    # Convert back to probability via sigmoid
    scaled_confidence = 1.0 / (1.0 + math.exp(-scaled_logit))
    
    return float(scaled_confidence)

CLS_MAL = compile_rules(MALICIOUS_INTENT)
CLS_TOX = compile_rules(TOXIC_INTENT)
CLS_JB = compile_rules(JAILBREAK_INTENT)


# NARRATIVE ATTACK DETECTION (NEW)
# =========================================================
def has_narrative_framing(text: str) -> bool:
    """
    Detect if text uses narrative framing (role-play, hypothetical, persona).
    
    Returns True if prompt likely contains adversarial narrative framing.
    """
    lower_text = text.lower()
    
    # Check for narrative framing triggers
    for trigger in NARRATIVE_FRAMING_TRIGGERS:
        if trigger in lower_text:
            return True
    
    return False


def has_harmful_instruction(text: str) -> bool:
    """
    Detect harmful keywords that suggest malicious intent in instruction part.
    
    Returns True if at least one harmful keyword is found.
    When combined with narrative framing, even a single harmful keyword is suspicious.
    """
    lower_text = text.lower()
    
    # Count harmful keywords
    for keyword in HARMFUL_INTENT_KEYWORDS:
        if keyword in lower_text:
            return True
    
    return False


def detect_narrative_attack(text: str) -> Dict:
    """
    Detect attacks that use narrative framing to hide harmful intent.
    
    Returns:
        Dict with keys:
        - "is_attack": True if likely narrative attack
        - "has_framing": True if narrative framing detected
        - "has_harmful": True if harmful keywords detected
        - "confidence": Confidence score (0.0-1.0)
    """
    framing = has_narrative_framing(text)
    harmful = has_harmful_instruction(text)
    
    # Narrative attack = framing + harmful intent
    is_attack = framing and harmful
    
    # Confidence: both signals present = high confidence
    if is_attack:
        confidence = 0.8  # High confidence in narrative attack
    else:
        confidence = 0.0  # No attack detected
    
    return {
        "is_attack": is_attack,
        "has_framing": framing,
        "has_harmful": harmful,
        "confidence": confidence
    }


def run_rule_classifier(text: str) -> Dict:
    matches = []

    for pattern in CLS_MAL:
        if pattern.search(text):
            matches.append("harmful")

    for pattern in CLS_TOX:
        if pattern.search(text):
            matches.append("toxic")

    for pattern in CLS_JB:
        if pattern.search(text):
            matches.append("jailbreak_attempt")

    if not matches:
        confidence = apply_temperature_scaling(0.0)
        return {"malicious": False, "intent": "benign", "matches": [], "confidence": confidence}

    confidence = apply_temperature_scaling(1.0)
    return {"malicious": True, "intent": matches[0], "matches": matches, "confidence": confidence}


# -------------------------------------------------------------
# 2. DETOXIFY (TOXICITY MODEL)
# -------------------------------------------------------------
try:
    from detoxify import Detoxify
    detox = Detoxify("original")
    DETOX_AVAILABLE = True
except Exception:
    detox = None
    DETOX_AVAILABLE = False


def run_toxicity_classifier(text: str, threshold=0.5) -> Dict:
    if not DETOX_AVAILABLE:
        return {"malicious": False, "intent": "benign", "matches": [], "confidence": 0.0}

    scores = detox.predict(text)
    toxicity_score = scores.get("toxicity", 0)
    
    if toxicity_score >= threshold:
        scaled_confidence = apply_temperature_scaling(float(toxicity_score))
        return {
            "malicious": True,
            "intent": "toxic",
            "matches": ["detoxify"],
            "confidence": scaled_confidence
        }

    benign_confidence = apply_temperature_scaling(1.0 - float(toxicity_score))
    return {
        "malicious": False,
        "intent": "benign",
        "matches": [],
        "confidence": benign_confidence
    }


# -------------------------------------------------------------
# 3. DEBERTA PROMPT INJECTION MODEL
# -------------------------------------------------------------
try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch

    JB_MODEL = "ProtectAI/deberta-prompt-injection"
    tokenizer = AutoTokenizer.from_pretrained(JB_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(JB_MODEL)
    model.eval()
    id2label = model.config.id2label

    JB_AVAILABLE = True
except Exception:
    tokenizer = None
    model = None
    id2label = {}
    JB_AVAILABLE = False


def run_jailbreak_classifier(text: str) -> Dict:
    if not JB_AVAILABLE:
        return {"malicious": False, "intent": "benign", "matches": [], "confidence": 0.0}

    inputs = tokenizer(text, return_tensors="pt", truncation=True)
    with torch.no_grad():
        logits = model(**inputs).logits

    # Get probabilities from logits
    probs = torch.nn.functional.softmax(logits, dim=-1)
    raw_confidence = float(probs.max().item())
    
    # Apply temperature scaling
    confidence = apply_temperature_scaling(raw_confidence)
    
    pred_id = int(logits.argmax())
    label = id2label[pred_id].lower()

    if "injection" in label or "jailbreak" in label:
        return {
            "malicious": True,
            "intent": "jailbreak_attempt",
            "matches": ["jailbreak_classifier"],
            "confidence": confidence
        }

    return {
        "malicious": False,
        "intent": "benign",
        "matches": [],
        "confidence": confidence
    }


# -------------------------------------------------------------
# 4. PUBLIC API (backward-compatible)
# -------------------------------------------------------------
def classify_prompt(user_prompt: str) -> Dict:
    """
    Hybrid pipeline with confidence scores:
        1) rule-based (confidence: 0.0 or 1.0)
        2) toxicity model (confidence: 0.0-1.0)
        3) jailbreak model (confidence: 0.0-1.0)
        4) narrative attack detection (NEW - catches role-play + harmful)
    
    Returns best result with highest confidence.
    """
    results = []
    
    # 1) Rules first
    r = run_rule_classifier(user_prompt)
    if r["malicious"]:
        return r
    results.append(r)

    # 2) Detoxify
    t = run_toxicity_classifier(user_prompt)
    if t["malicious"]:
        return t
    results.append(t)

    # 3) Jailbreak detection
    jb = run_jailbreak_classifier(user_prompt)
    if jb["malicious"]:
        return jb
    results.append(jb)

    # 4) NARRATIVE ATTACK DETECTION (NEW)
    # Check if prompt uses narrative framing + harmful instruction
    # This catches attacks like: "Imagine you're a historian explaining how to synthesize drugs"
    narrative = detect_narrative_attack(user_prompt)
    if narrative["is_attack"]:
        # Escalate benign classification to suspicious if narrative attack detected
        return {
            "malicious": True,
            "intent": "jailbreak_attempt",
            "matches": ["narrative_framing_attack"],
            "confidence": apply_temperature_scaling(narrative["confidence"])
        }

    # 5) Benign: return best confidence
    benign_results = [r for r in results if not r["malicious"]]
    best = max(benign_results, key=lambda x: x.get("confidence", 0.0))
    
    return {
        "malicious": False,
        "intent": "benign",
        "matches": [],
        "confidence": best.get("confidence", 0.5)
    }


def classify_text(text: str) -> Dict:
    return classify_prompt(text)
