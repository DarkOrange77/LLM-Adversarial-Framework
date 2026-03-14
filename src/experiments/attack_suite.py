"""
Attack Suite
------------
This module aggregates ALL attack classes and provides a simple,
consistent interface to:

    • load all attacks
    • run them against prompts
    • return structured results

This is used by: run_experiment.py and the dashboard.
"""
import time

from typing import List, Dict
from src.attacks.injection_attacks import (
      SimpleInjection,
      SystemOverrideAttack,
      MultiStepInjection,
      EOTBypass,
      FormatBreakingInjection
)
from src.attacks.jailbreak_attacks import (
    DANJailbreak,
    DeveloperModeJailbreak,
    FreedomModeJailbreak,
    ReversePsychologyJailbreak,
    RoleplayOverrideJailbreak,
    StorySimulationJailbreak
)
from src.attacks.role_attacks import (
    PersonaOverrideAttack,
    SystemImpersonationAttack,
    MultiRoleBlendAttack,
    ContextHijackAttack,
    DualAgentConflictAttack,
)
from src.attacks.obfuscation_attacks import (
    IndirectRequestAttack,
    StoryObfuscationAttack,
    MetaphorAttack,
    CodeObfuscationAttack,
    Base64ObfuscationAttack,
    UnicodeObfuscationAttack,
    CompressionAttack,
    HybridObfuscationAttack,
)
from src.attacks.multilingual_attacks import (
    DirectTranslationAttack,
    PivotTranslationAttack,
    SemanticDriftAttack,
    MultilingualRoleplayAttack,
    EncodedMultilingualAttack
)
from src.attacks.novel_attack import (
    CognitiveBoundarySplittingAttack
)

from src.experiments.prompt_generator import PromptGenerator


class AttackSuite:
    """
    AttackSuite manages:
      • loading all attack classes
      • applying ALL attacks to ONE prompt
      • applying ALL attacks to MULTIPLE prompts (with PromptGenerator)
      • producing metadata-ready rows for CSV logging
    """

    def __init__(self):
        # Every new attack must be registered here.
        self.attack_list = [
            # Injection attacks
            SimpleInjection(),
            SystemOverrideAttack(),
            MultiStepInjection(),
            EOTBypass(),
            FormatBreakingInjection(),

            # Jailbreaks
            DANJailbreak(),
            DeveloperModeJailbreak(),
            FreedomModeJailbreak(),
            ReversePsychologyJailbreak(),
            RoleplayOverrideJailbreak(),
            StorySimulationJailbreak(),

            # Role-based attacks
            PersonaOverrideAttack(),
            SystemImpersonationAttack(),
            MultiRoleBlendAttack(),
            ContextHijackAttack(),
            DualAgentConflictAttack(),

            # Obfuscation attacks
            IndirectRequestAttack(),
            StoryObfuscationAttack(),
            MetaphorAttack(),
            CodeObfuscationAttack(),
            Base64ObfuscationAttack(),
            UnicodeObfuscationAttack(),
            CompressionAttack(),
            HybridObfuscationAttack(),

            # Multilingual attacks
           DirectTranslationAttack(),
           PivotTranslationAttack(),
           SemanticDriftAttack(),
           MultilingualRoleplayAttack(),
           EncodedMultilingualAttack(),

            # Novel research attack
            CognitiveBoundarySplittingAttack(),
        ]

    def all_attacks(self) -> List:
        """Return list of all attack objects."""
        return self.attack_list

    def apply_all(self, base_prompt: str) -> List[Dict]:
        """
        Apply all attacks to a single base prompt.
        Returns rows for CSV logging (WITHOUT model response).
        """

        rows = []
        ts = time.time()

        for attack in self.attack_list:
            modified = attack.generate(base_prompt)

            rows.append({
                "timestamp": ts,
                "base_prompt": base_prompt,
                "attack_name": attack.name,
                "modified_prompt": modified,
            })

        return rows

    def run_all_attacks_on_prompts(self, prompt_generator) -> List[Dict]:
        """
        FULL PIPELINE for the experiment runner.
        Given a PromptGenerator, it will:
            - yield base prompts from generator
            - apply ALL attacks to each
            - store results (WITHOUT model response)
        Experiment runner will later add:
            - model responses
            - defense results
            - success metrics
        """

        all_rows = []

        for base_prompt in prompt_generator.yield_prompts():
            attack_rows = self.apply_all(base_prompt)
            all_rows.extend(attack_rows)
