"""Tests for phone number detection, alone and through the full engine.

Every number is made up: Kenyan numbers in valid but arbitrary ranges, and
the UK's reserved drama range (020 7946 0xxx).
"""

from __future__ import annotations

import pytest

from finance_redactor.config import DEFAULT_SETTINGS
from finance_redactor.domain.entities import DetectionSource
from finance_redactor.infrastructure.detection.financial_recognizers import (
    PATTERN_SCORE,
)
from finance_redactor.infrastructure.detection.phone_recognizer import (
    build_phone_recognizer,
)


def _phones(text: str) -> list[str]:
    recognizer = build_phone_recognizer(DEFAULT_SETTINGS.phone_regions)
    return [text[r.start : r.end] for r in recognizer.analyze(text, ["PHONE_NUMBER"])]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Call 0712 345 678 today", "0712 345 678"),
        ("Tel: 0712345678", "0712345678"),
        ("Mobile 0712-345-678", "0712-345-678"),
        ("+254 712 345 678", "+254 712 345 678"),
        ("254712345678", "254712345678"),
        ("New line 0110 123 456", "0110 123 456"),
        ("Office 020 1234567", "020 1234567"),
        # A country code makes any country's number match.
        ("London office +44 20 7946 0958", "+44 20 7946 0958"),
    ],
)
def test_phone_numbers_are_matched(text, expected) -> None:
    assert _phones(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "Invoice 0123456789",
        "Staff ID 10010",
        "Card 4111 1111 1111 1111",
        "IBAN GB82 WEST 1234 5698 7654 32",
        "Amount 1,234,567.00",
        "Date 2024-01-15",
        "Ref 20240115",
        "Paybill 123456",
        # A US local format: matching these would mask a third of 10-digit
        # reference numbers, so only numbers with +1 are caught.
        "(202) 555-0143",
    ],
)
def test_lookalike_numbers_are_not_matched(text) -> None:
    assert _phones(text) == []


def test_engine_masks_phone_numbers_as_a_pattern_match(regex_engine) -> None:
    detections = regex_engine().analyze(
        "Contact: 0712 345 678 or +44 20 7946 0958",
        list(DEFAULT_SETTINGS.supported_entities),
        DEFAULT_SETTINGS.max_threshold,
    )

    assert [(d.entity_type, d.text) for d in detections] == [
        ("PHONE_NUMBER", "0712 345 678"),
        ("PHONE_NUMBER", "+44 20 7946 0958"),
    ]
    assert {d.source for d in detections} == {DetectionSource.PATTERN}
    assert DEFAULT_SETTINGS.fixed_masks["PHONE_NUMBER"] == "[PHONE]"


def test_engine_replaces_presidios_default_phone_recognizer(regex_engine) -> None:
    """Presidio's own one would add US formats and its low 0.4 score."""
    detections = regex_engine().analyze("(202) 555-0143", ["PHONE_NUMBER"], 0.35)
    assert detections == []


def test_the_threshold_slider_cannot_switch_off_phone_masks() -> None:
    assert DEFAULT_SETTINGS.max_threshold <= PATTERN_SCORE
