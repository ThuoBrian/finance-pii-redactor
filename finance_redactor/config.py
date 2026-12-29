"""Single source of truth for tunable settings.

Replaces the scattered module-level constants in the old ``redactor/config.py``
with one immutable ``Settings`` object that can be constructed with overrides
(useful for tests) and injected from the composition root.
"""

from __future__ import annotations

import dataclasses
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType


def _local_settings_file() -> Path:
    """Path to a small per-user settings file this app itself writes.

    Lives in the user's home directory (survives code updates/reinstalls,
    unlike anything inside the repo's own folder) rather than the repo,
    since it's a machine-local runtime preference, not project config.
    Written by the in-app "Set up shared master list" dialog (see
    finance_redactor/presentation/api/master_list.py), which exists
    specifically so a shared Box folder location can be picked from the UI
    instead of an OS environment variable that needs a fresh terminal/process
    to take effect (see docs/troubleshooting.md's "0 names" entry). Resolved fresh on
    every call (not cached at import time) so tests can monkeypatch
    ``Path.home``.
    """
    return Path.home() / ".finance_pii_redactor" / "settings.json"


def _read_local_settings() -> dict[str, object]:
    """Return the per-user settings, or ``{}`` if missing or unreadable."""
    try:
        loaded = json.loads(_local_settings_file().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _update_local_settings(**values: object) -> None:
    """Merge ``values`` into the per-user settings file, keeping other keys."""
    data = _read_local_settings()
    data.update(values)
    settings_file = _local_settings_file()
    settings_file.parent.mkdir(parents=True, exist_ok=True)
    settings_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_persisted_master_list_dir() -> Path | None:
    """Return the master-list folder saved via the in-app setup dialog, if any."""
    value = _read_local_settings().get("master_list_dir")
    return Path(value) if isinstance(value, str) and value else None


def save_master_list_dir(path: Path) -> None:
    """Persist ``path`` as the master-list folder for all future launches.

    Takes precedence over ``FPR_MASTER_LIST_DIR`` (see ``_resolve_data_dir``)
    and applies on the very next read - no environment variable, registry
    change, or app restart required.
    """
    _update_local_settings(master_list_dir=str(path))


def master_list_setup_skipped() -> bool:
    """Return True if the user chose "Skip for now" on the 0-names dialog."""
    return _read_local_settings().get("master_list_setup_skipped") is True


def set_master_list_setup_skipped(skipped: bool) -> None:
    """Remember (or forget) the 0-names dialog's "Skip for now" across launches.

    The master-list API clears it as soon as a list loads with names, so a later
    return to 0 names (a moved or renamed workbook) prompts again.
    """
    _update_local_settings(master_list_setup_skipped=skipped)


def _resolve_data_dir() -> Path:
    """Resolve the folder the master-list workbook is read from.

    Defaults to a top-level ``data/`` folder next to the package - user-owned
    config, kept separate from the code and out of git. (Resolved from this
    file: finance_redactor/config.py -> repo root -> data/.)

    Checked in order:

    1. The folder saved via the in-app "Set up shared master list" dialog
       (``read_persisted_master_list_dir``) - wins over the environment
       variable below once set, since it's the easier mechanism for a user to
       manage and applies immediately rather than needing a restart.
    2. The ``FPR_MASTER_LIST_DIR`` environment variable, so a team can instead
       point every teammate's install at one shared, access-controlled
       location (e.g. a permissioned SharePoint/network-drive folder) instead
       of each person maintaining an independent local copy - see
       ``data/README.md`` and ``docs/troubleshooting.md``.
    3. The local ``data/`` folder next to the package.

    The master list is Confidential (real names), so a shared location from
    either mechanism must itself be access-controlled; this only changes
    *where* the file is read from, never how it's handled.
    """
    persisted = read_persisted_master_list_dir()
    if persisted:
        return persisted
    override = os.environ.get("FPR_MASTER_LIST_DIR")
    if override:
        return Path(override)
    return Path(__file__).parent.parent / "data"


# The master list lives in a top-level ``data/`` folder next to the package by
# default. It is now an Excel workbook with one sheet per category.
_DATA_DIR = _resolve_data_dir()

# Maps a master-list ``category`` to its pseudonym prefix and the entity type the
# detector uses for it. Several categories may share one entity type (Vendor and
# Funder are both ORGANIZATION) but keep distinct prefixes.
_DEFAULT_CATEGORIES: Mapping[str, tuple[str, str]] = MappingProxyType(
    {
        "Staff": ("STF", "PERSON"),
        "Vendor": ("VND", "ORGANIZATION"),
        "Funder": ("FND", "ORGANIZATION"),
    }
)

# Prefix used when a detected name is not in the master list and an auto/placeholder
# pseudonym must be generated (keyed by entity type).
#
# Only add entity types here that identify a person/organization, or - like
# "CUSTOM" - a deliberate ad-hoc redaction target the user typed into the
# PDF/Word flows' "words to redact" box (see domain/custom_words.py). Bank and
# payment details never belong here: they are masked via `_DEFAULT_FIXED_MASKS`
# below and must never get a pseudonym, because a pseudonym puts the raw value
# into the crosswalk. Do NOT add other non-name entity types (e.g. Presidio's
# "DATE_TIME") to this map or to `supported_entities` below: dates/times aren't the PII this tool exists to
# protect, and pseudonymizing them (e.g. turning "Jan-26" into a fake ID) is
# noise, not redaction. Adding one carelessly is also a silent risk - any
# entity type missing from this map falls back to `entity_type[:3].upper()` in
# `Pseudonymizer._auto_pseudonym` (domain/pseudonyms.py) instead of raising an
# error, so "DATE_TIME" would quietly mint "DAT-AUTO-<hash>" ids rather than
# failing loudly. ("CUSTOM"[:3].upper() would itself produce "CUS", not "CST" -
# it's listed explicitly below rather than relying on that fallback.)
_DEFAULT_AUTO_PREFIXES: Mapping[str, str] = MappingProxyType(
    {
        "PERSON": "PSN",
        "ORGANIZATION": "ORG",
        "EMAIL_ADDRESS": "EML",
        "URL": "URL",
        "CUSTOM": "CST",
    }
)

# Bank and payment details, phone numbers and postal/street addresses are
# replaced with a fixed mask, not a pseudonym: there is nothing to decode, and they never enter
# the crosswalk or the PDF mapping file. Kept short because the PDF gateway
# draws the replacement inside the original text's box. Detection lives in
# Presidio's card/IBAN recognizers and in infrastructure/detection/
# financial_recognizers.py, phone_recognizer.py and address_recognizers.py.
_DEFAULT_FIXED_MASKS: Mapping[str, str] = MappingProxyType(
    {
        "CREDIT_CARD": "[CARD]",
        "IBAN_CODE": "[IBAN]",
        "KE_BANK_ACCOUNT": "[ACCOUNT]",
        "MPESA_NUMBER": "[MPESA]",
        "SWIFT_CODE": "[SWIFT]",
        "PHONE_NUMBER": "[PHONE]",
        "ADDRESS": "[ADDRESS]",
    }
)

# Maps a master-list ``category`` to the Excel sheet name that contains it.
_DEFAULT_CATEGORY_SHEETS: Mapping[str, str] = MappingProxyType(
    {
        "Staff": "Staff",
        "Vendor": "Vendors",
        "Funder": "Funders",
    }
)


@dataclass(frozen=True)
class Settings:
    """Immutable application configuration.

    Defaults reproduce the tool's behavior; detection tuning lives here alongside
    the pseudonymization vocabulary (categories and auto-id prefixes).
    """

    language: str = "en"
    spacy_model: str = "en_core_web_lg"
    # A second name model that only adds detections on top of spaCy. The
    # detection harness (eval/) showed it catches names spaCy misses: alone in
    # table cells, initials, "Surname, Given" and lone surnames. None turns
    # it off. The revision pins the exact model files; 0.5 was the strictest
    # cut-off that kept those gains.
    gliner_model: str | None = "urchade/gliner_multi_pii-v1"
    gliner_revision: str = "1fcf13e85f4eef5394e1fcd406cf2ca9ea82351d"
    gliner_threshold: float = 0.5
    # Countries whose local phone formats ("0712 345 678") are matched. A
    # number with its country code ("+44 ...") is matched from any country.
    # More regions mean more reference numbers masked by mistake: US formats
    # match about a third of random 10-digit numbers. See phone_recognizer.py.
    phone_regions: tuple[str, ...] = ("KE",)
    # Names, organizations, emails and websites, plus the masked bank/payment,
    # phone and address types in `fixed_masks` - see the note on `_DEFAULT_AUTO_PREFIXES` above
    # for why other non-name types (e.g. DATE_TIME) must never be added here.
    supported_entities: tuple[str, ...] = (
        "PERSON",
        "ORGANIZATION",
        "EMAIL_ADDRESS",
        "URL",
        *_DEFAULT_FIXED_MASKS,
    )
    categories: Mapping[str, tuple[str, str]] = _DEFAULT_CATEGORIES
    category_sheets: Mapping[str, str] = _DEFAULT_CATEGORY_SHEETS
    auto_prefixes: Mapping[str, str] = _DEFAULT_AUTO_PREFIXES
    fixed_masks: Mapping[str, str] = _DEFAULT_FIXED_MASKS
    custom_match_score: float = 0.9
    default_threshold: float = 0.35
    # Highest value the Confidence threshold slider allows. Equal to the score
    # of the bank-account, M-Pesa and SWIFT patterns (financial_recognizers.py),
    # so no slider setting can stop those being masked. It also stays below
    # custom_match_score, so master-list names always match.
    max_threshold: float = 0.85
    fuzzy_match_threshold: float = 0.84
    # Confidence shown for an ad-hoc "words to redact" match (domain/custom_words.py) -
    # an exact, user-typed term is maximal confidence, unlike a spaCy model guess.
    custom_words_score: float = 1.0
    names_dir: Path = field(default=_DATA_DIR)

    @property
    def master_list_file(self) -> Path:
        """Path to the Excel master list (sheets: Vendors, Funders, Staff)."""
        return self.names_dir / "Names List - Organized.xlsx"


DEFAULT_SETTINGS = Settings()


def current_settings() -> Settings:
    """Return ``Settings`` with ``names_dir`` re-resolved fresh, not cached.

    ``DEFAULT_SETTINGS.names_dir`` is fixed once at import time. Call this
    instead anywhere the master-list folder might have changed since then -
    namely ``app.py``, which calls it on every request that needs the master
    list (the module itself is only imported once per process, so
    ``DEFAULT_SETTINGS`` alone would never notice a change). Re-resolving
    here is what allows a folder saved via the in-app "Set up shared master
    list" dialog to take effect on the very next request, with no restart.
    """
    return dataclasses.replace(DEFAULT_SETTINGS, names_dir=_resolve_data_dir())
