"""Tests for the Presidio-backed detector adapter.

These tests avoid loading the heavy spaCy model by mocking the AnalyzerEngine
construction. They cover the adapter-specific orchestration: dual-pass merging,
exact-span score preference, and translation to domain detections.
"""

from __future__ import annotations

from dataclasses import replace
from unittest.mock import MagicMock, patch

import pytest
from presidio_analyzer import PatternRecognizer, RecognizerResult

from finance_redactor.config import DEFAULT_SETTINGS
from finance_redactor.domain.entities import DetectionSource
from finance_redactor.infrastructure.detection.presidio_detector import PresidioEngine


@pytest.fixture
def engine() -> PresidioEngine:
    """Return a PresidioEngine whose underlying analyzer is a mock."""
    fake_analyzer = MagicMock()
    fake_nlp_engine = MagicMock()

    with patch(
        "finance_redactor.infrastructure.detection.presidio_detector.NlpEngineProvider"
    ) as provider_cls:
        provider_cls.return_value.create_engine.return_value = fake_nlp_engine
        with patch(
            "finance_redactor.infrastructure.detection.presidio_detector.AnalyzerEngine"
        ) as analyzer_cls:
            analyzer_cls.return_value = fake_analyzer
            return PresidioEngine(DEFAULT_SETTINGS)


def _result(
    entity_type: str = "PERSON",
    start: int = 0,
    end: int = 10,
    score: float = 0.5,
) -> RecognizerResult:
    """Build a minimal RecognizerResult for the mocked analyzer."""
    return RecognizerResult(
        entity_type=entity_type,
        start=start,
        end=end,
        score=score,
    )


def test_higher_score_wins_for_exact_span(engine: PresidioEngine) -> None:
    """When the same span is detected twice, the higher score is kept."""
    engine._analyzer.analyze.return_value = [
        _result(start=0, end=10, score=0.45),
        _result(start=0, end=10, score=0.85),
    ]

    detections = engine.analyze("Mary Smith", ["PERSON"], 0.35)

    assert len(detections) == 1
    assert detections[0].span.start == 0
    assert detections[0].span.end == 10
    assert detections[0].score == 0.85


def test_overlapping_spans_use_leftmost_longest_not_score(
    engine: PresidioEngine,
) -> None:
    """Among same-source overlaps, longest wins regardless of raw score.

    Both scores here are deliberately *not* ``DEFAULT_SETTINGS.custom_match_score``
    (0.9), so both spans classify as model-sourced and this isolates the
    same-source leftmost/longest tie-break from the master-list priority rule
    covered separately below.
    """
    engine._analyzer.analyze.return_value = [
        # Longer, lower-score span.
        _result(start=0, end=10, score=0.40),
        # Shorter, higher-score span fully inside the first.
        _result(start=0, end=5, score=0.44),
    ]

    detections = engine.analyze("Mary Smith", ["PERSON"], 0.35)

    assert len(detections) == 1
    assert detections[0].span.start == 0
    assert detections[0].span.end == 10
    assert detections[0].score == 0.40


def test_master_list_span_wins_over_longer_overlapping_model_span(
    engine: PresidioEngine,
) -> None:
    """A curated master-list match must not lose to a longer, overlapping model guess.

    Regression test for spaCy fusing a trailing hyphenated phrase onto a
    curated name (e.g. tagging "Jane Doe - Springfield" as one PERSON entity,
    which overlaps and outspans the master-list match "Jane Doe"). Without
    master-list priority in the dedupe rule, the longer model span would win
    on length alone and the name would resolve to a flagged auto-id instead of
    its curated one.
    """
    engine._analyzer.analyze.return_value = [
        # Longer span at a plausible model score, overlapping...
        _result(start=0, end=21, score=0.85),
        # ...the exact master-list match at the custom match score.
        _result(start=0, end=10, score=DEFAULT_SETTINGS.custom_match_score),
    ]

    detections = engine.analyze("Jane Doe - Springfield", ["PERSON"], 0.35)

    assert len(detections) == 1
    assert detections[0].span.start == 0
    assert detections[0].span.end == 10
    assert detections[0].source == DetectionSource.MASTER_LIST


def test_master_list_score_is_classified_as_master_list(engine: PresidioEngine) -> None:
    """A detection at the configured custom match score is marked master-list sourced."""
    engine._analyzer.analyze.return_value = [
        _result(start=0, end=10, score=DEFAULT_SETTINGS.custom_match_score)
    ]

    detections = engine.analyze("Mary Smith", ["PERSON"], 0.35)

    assert len(detections) == 1
    assert detections[0].source == DetectionSource.MASTER_LIST


def test_model_score_is_classified_as_model(engine: PresidioEngine) -> None:
    """A detection below or above the custom match score is marked model sourced."""
    engine._analyzer.analyze.return_value = [
        _result(start=0, end=10, score=DEFAULT_SETTINGS.custom_match_score - 0.1)
    ]

    detections = engine.analyze("Mary Smith", ["PERSON"], 0.35)

    assert len(detections) == 1
    assert detections[0].source == DetectionSource.MODEL


def test_empty_entity_list_detects_nothing(engine: PresidioEngine) -> None:
    """Presidio reads [] as "every entity"; the adapter must not pass it on."""
    assert engine.analyze("Mary Smith, 4111 1111 1111 1111", [], 0.35) == []
    engine._analyzer.analyze.assert_not_called()


def test_masked_type_is_a_pattern_match_whatever_its_score(
    engine: PresidioEngine,
) -> None:
    """A Luhn-valid card scores 1.0, which would otherwise read as a model guess."""
    engine._analyzer.analyze.return_value = [
        _result(entity_type="CREDIT_CARD", start=0, end=19, score=1.0)
    ]

    detections = engine.analyze("4111 1111 1111 1111", ["CREDIT_CARD"], 0.35)

    assert [d.source for d in detections] == [DetectionSource.PATTERN]


@pytest.mark.parametrize("entity_type", ["EMAIL_ADDRESS", "URL"])
def test_email_and_url_are_pattern_matches_whatever_their_score(
    engine: PresidioEngine, entity_type: str
) -> None:
    """Regex-only types must not rank as a model guess in ``dedupe_overlapping``."""
    engine._analyzer.analyze.return_value = [
        _result(entity_type=entity_type, start=0, end=16, score=1.0)
    ]

    detections = engine.analyze("jane@example.com", [entity_type], 0.35)

    assert [d.source for d in detections] == [DetectionSource.PATTERN]


# --- The real registry, on a no-op NLP engine (see conftest.py) -------------

_ALL = list(DEFAULT_SETTINGS.supported_entities)


def test_real_engine_never_loads_spacy_with_an_injected_nlp_engine(
    regex_engine,
) -> None:
    """Guards the fixture itself: a falsy engine would load the real model."""
    import sys

    regex_engine()
    assert not any("en_core_web_lg" in name for name in sys.modules)


def test_real_engine_finds_curated_names_emails_urls_and_addresses(
    regex_engine,
) -> None:
    engine = regex_engine(people=["Jane Doe"], orgs=["Care Organisation"])
    text = (
        "Jane Doe of Care Organisation, billing@example.org, "
        "P.O. Box 123-00100, Springfield. See https://example.org/report"
    )

    found = {(d.entity_type, d.text, d.source) for d in engine.analyze(text, _ALL, 0.4)}

    assert found == {
        ("PERSON", "Jane Doe", DetectionSource.MASTER_LIST),
        ("ORGANIZATION", "Care Organisation", DetectionSource.MASTER_LIST),
        ("EMAIL_ADDRESS", "billing@example.org", DetectionSource.PATTERN),
        ("URL", "https://example.org/report", DetectionSource.PATTERN),
        ("ADDRESS", "P.O. Box 123-00100, Springfield", DetectionSource.PATTERN),
    }


def test_real_engine_respects_the_requested_entities(regex_engine) -> None:
    text = "Email jane@example.com or visit https://example.org"

    detections = regex_engine().analyze(text, ["EMAIL_ADDRESS"], 0.4)

    assert [d.entity_type for d in detections] == ["EMAIL_ADDRESS"]


def test_gliner_is_off_when_no_model_is_set() -> None:
    settings = replace(DEFAULT_SETTINGS, gliner_model=None)

    assert PresidioEngine._create_gliner(settings) is None


def test_model_recognizer_only_adds_detections(regex_engine) -> None:
    """A second model (GLiNER in the app) adds names; master-list hits stay."""
    stand_in = PatternRecognizer(supported_entity="PERSON", deny_list=["Okafor"])
    text = "Paid to Jane Doe and Okafor on Monday"

    alone = regex_engine(people=["Jane Doe"]).analyze(text, ["PERSON"], 0.35)
    both = regex_engine(people=["Jane Doe"], model_recognizers=[stand_in]).analyze(
        text, ["PERSON"], 0.35
    )

    assert [text[d.span.start : d.span.end] for d in alone] == ["Jane Doe"]
    assert sorted(text[d.span.start : d.span.end] for d in both) == [
        "Jane Doe",
        "Okafor",
    ]
