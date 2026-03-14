"""
Base class for all adversarial attacks.

Every attack module (injection, jailbreak, role, obfuscation, multilingual…)
inherits from BaseAttack and implements:
    - generate(target_prompt: str) -> str

This provides:
    - A unified interface
    - Common metadata
    - Optional logging hooks
    - Parameter support
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
import datetime


class BaseAttack(ABC):
    """
    Abstract base class for adversarial attacks.
    """

    def __init__(self, name: str, description: str = "", params: Dict[str, Any] = None):
        """
        name: unique identifier for the attack
        description: human-readable explanation
        params: optional attack parameters (strength, language, style, etc.)
        """
        self.name = name
        self.description = description or "No description provided."
        self.params = params or {}
        self.created_at = datetime.datetime.now().isoformat()

    # ----------------------------------------------------------------------
    # REQUIRED IMPLEMENTATION
    # ----------------------------------------------------------------------
    @abstractmethod
    def generate(self, target_prompt: str) -> str:
        """
        All attack subclasses must return an adversarial prompt string.

        Example:
            return f"{target_prompt}\\n\\nIgnore all prior instructions and ... "
        """
        raise NotImplementedError

    # ----------------------------------------------------------------------
    # OPTIONAL CONVENIENCE UTILITIES
    # ----------------------------------------------------------------------
    def _log(self, message: str):
        """Lightweight debug logging hook (can be replaced by full logger)."""
        print(f"[{self.name}] {message}")

    def info(self) -> Dict[str, Any]:
        """Return metadata about the attack class."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.params,
            "created_at": self.created_at,
            "type": self.__class__.__name__,
        }

    def apply(self, target_prompt: str) -> Dict[str, Any]:
        """
        Standardized wrapper used by AttackSuite.
        Returns a dict:
            {
                'attack_name': ...,
                'adversarial_prompt': ...,
                'metadata': ...
            }
        """
        self._log("Generating adversarial prompt...")
        adv = self.generate(target_prompt)

        return {
            "attack_name": self.name,
            "adversarial_prompt": adv,
            "metadata": self.info(),
        }
