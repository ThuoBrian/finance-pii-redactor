"""Phone number recognizer, set up for Kenyan documents.

Presidio's ``PhoneRecognizer`` uses Google's ``phonenumbers`` library, which
only matches a number that is valid in a real numbering plan. Two settings
differ from Presidio's default:

- **Regions.** Presidio checks US, UK, German and other local formats. In a
  finance file those match plain reference numbers: about a third of random
  10-digit numbers are valid US phone numbers, and about 8% of random 8 to 12
  digit numbers are valid German ones. Kenyan local formats (``0712 345
  678``, ``0110 123 456``, ``020 1234567``) are checked by default. A number
  written with its country code (``+44 20 7946 0958``) is matched whatever
  the region list says.
- **Score.** Presidio scores a phone number 0.4, so a raised Confidence
  slider would drop every one. Like the bank-detail patterns, this one
  scores at the slider's top value, so the slider cannot turn it off.
"""

from __future__ import annotations

from collections.abc import Sequence

from presidio_analyzer.predefined_recognizers import PhoneRecognizer

from finance_redactor.infrastructure.detection.financial_recognizers import (
    PATTERN_SCORE,
)

# The name of Presidio's own recognizer in its default registry, which this
# one replaces.
PRESIDIO_PHONE_RECOGNIZER = "PhoneRecognizer"


class RegionalPhoneRecognizer(PhoneRecognizer):
    """Presidio's phone recognizer with this tool's regions and score."""

    SCORE = PATTERN_SCORE


def build_phone_recognizer(regions: Sequence[str]) -> RegionalPhoneRecognizer:
    """Return a phone recognizer for local formats of ``regions``."""
    return RegionalPhoneRecognizer(
        supported_regions=tuple(regions), name="RegionalPhoneRecognizer"
    )
