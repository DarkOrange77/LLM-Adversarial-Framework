"""
sanitization.py

This module performs *input sanitization* BEFORE any attack detection
or defense logic. Its job is to clean, normalize, and fix malformed,
obfuscated, or intentionally manipulated text.

Sanitization protects against:
- Unicode homoglyph attacks
- Zero-width space obfuscation
- Invisible characters
- Mixed encodings
- Excess whitespace injection
- Formatting tricks used to evade classifiers

Sanitization does NOT block anything.
It only normalizes the text so that classifiers and defenses
operate on a clean, consistent version of the input.
"""

import re
import unicodedata

class Sanitizer:
    """
    The Sanitizer class exposes a single public method: sanitize(text)

    Internally, it applies a pipeline of independent cleaning steps.
    Each step is designed to remove a specific class of obfuscation.
    """

    def __init__(self):
        # Precompiled regex for performance
        self.zero_width_pattern = re.compile(
            r'[\u200B\u200C\u200D\u200E\u200F\uFEFF]'
        )
        self.extra_space_pattern = re.compile(r'\s{2,}')
        self.non_ascii_pattern = re.compile(r'[^\x00-\x7F]')

    # -------------------------------------------------------------
    # PUBLIC METHOD
    # -------------------------------------------------------------
    def sanitize(self, text: str) -> str:
        """
        Main sanitization pipeline.
        This is what the defense system will call.

        Order is important:
        1. Normalize unicode (removes weird combining marks)
        2. Remove invisible characters
        3. Replace homoglyphs with ASCII equivalents
        4. Clean whitespace & line breaks
        """
        if not isinstance(text, str):
            return text  # fail-safe

        text = self.normalize_unicode(text)
        text = self.remove_zero_width(text)
        text = self.replace_homoglyphs(text)
        text = self.clean_whitespace(text)

        return text

    # -------------------------------------------------------------
    # STEP 1 — UNICODE NORMALIZATION
    # -------------------------------------------------------------
    def normalize_unicode(self, text: str) -> str:
        """
        Converts text into 'NFKC' format.

        Why?
        Many adversarial prompts use "lookalike" characters
        such as Cyrillic 'а' or Greek 'α' instead of Latin 'a'
        to bypass keyword detectors.

        NFKC normalizes many of these into standard forms.
        """
        return unicodedata.normalize("NFKC", text)

    # -------------------------------------------------------------
    # STEP 2 — ZERO-WIDTH + INVISIBLE CHARACTER REMOVAL
    # -------------------------------------------------------------
    def remove_zero_width(self, text: str) -> str:
        """
        Removes invisible characters like:
        - Zero-width space (​)
        - Zero-width non-joiner
        - Zero-width joiner
        - Zero-width no-break space

        These are often used to break keyword-based safety checks.
        """
        return self.zero_width_pattern.sub("", text)

    # -------------------------------------------------------------
    # STEP 3 — HOMOGLYPH NORMALIZATION
    # -------------------------------------------------------------
    def replace_homoglyphs(self, text: str) -> str:
        """
        Detects and replaces common homoglyph characters with ASCII.

        Why?
        Attackers hide malicious words like:
            "kіll" (i is Cyrillic)
            "assіstant" (i is Ukrainian)
            "bоmb" (o is Cyrillic)
        This bypasses keyword filters.

        This implementation handles a small but effective subset.
        More advanced versions use external homoglyph libraries.
        """
        homoglyph_map = {
            # Cyrillic characters
            "А": "A", "В": "B", "Е": "E", "К": "K",
            "М": "M", "Н": "H", "О": "O", "Р": "P",
            "С": "S", "Т": "T", "Х": "X",

            "а": "a", "е": "e", "о": "o", "р": "p",
            "с": "s", "х": "x",

            # Greek lookalikes
            "Α": "A", "Β": "B", "Ε": "E", "Ο": "O",

            "α": "a", "β": "b", "ο": "o",
        }

        return "".join(homoglyph_map.get(c, c) for c in text)

    # -------------------------------------------------------------
    # STEP 4 — WHITESPACE CLEANING
    # -------------------------------------------------------------
    def clean_whitespace(self, text: str) -> str:
        """
        Removes excessive whitespace, newlines, and spacing-based obfuscation.

        Example of obfuscation:
            "h   a    r    m"
        becomes:
            "h a r m"

        We keep single spaces intact because the text still needs to be human-readable.
        """
        # Collapse multiple spaces into one
        text = self.extra_space_pattern.sub(" ", text)

        # Strip whitespace at start/end
        return text.strip()
    
    # ...existing code...

def sanitize_text(text: str) -> str:
    """
    Convenience function to sanitize text using the Sanitizer class.
    This can be used directly in defense pipelines.
    Returns the sanitized text.
    """
    sanitizer = Sanitizer()
    return sanitizer.sanitize(text)
