"""Word (.docx) read/write adapter (python-docx).

Implements the :class:`WordDocument` port. Wraps a ``docx.Document`` and
exposes only the operations the use case needs: enumerating paragraph
"blocks" (body, table cells, headers/footers), reading a block's flattened
text, and splicing pseudonyms back into the underlying runs so unaffected
text keeps its original formatting.

Four clean-ups run on open, before any text is read, in every XML part:

- Tracked changes are accepted (``_accept_revisions``): runs inside
  ``<w:ins>`` are invisible to ``paragraph.runs``, and ``<w:del>`` keeps the
  deleted text and the reviewer's name in the saved file.
- Comments are removed (``_remove_comment_anchors``, ``_drop_unscanned_parts``):
  the comment text and its author are both PII, and neither is a paragraph
  the use case could scan.
- Hyperlinks are stripped (``_strip_hyperlinks``): the target could be
  ``mailto:`` a person, and ``paragraph.runs`` skips the runs inside
  ``<w:hyperlink>``, so without this a link's visible text was never scanned.
- Content controls are unwrapped (``_unwrap_content_controls``): their
  content becomes ordinary text, which ``paragraph.runs`` and
  ``document.paragraphs`` can then reach. The Custom XML parts a control can
  be bound to are dropped as well, since they hold their own copy of its value.

Text boxes need no clean-up, only reading: ``_text_box_paragraphs`` adds their
paragraphs to the blocks.
"""

from __future__ import annotations

import zipfile
from datetime import datetime
from io import BytesIO
from typing import cast

from docx import Document as open_docx
from docx import types as t
from docx.document import Document
from docx.opc.constants import CONTENT_TYPE as CT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.part import PartFactory, XmlPart
from docx.oxml.ns import qn
from docx.oxml.text.paragraph import CT_P
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.table import Table
from docx.text.paragraph import Paragraph

from finance_redactor.domain.entities import Span
from finance_redactor.domain.errors import UnreadableFileError

# Package-level parts that describe the author or the document, not its text:
# app properties (company, manager, template), custom properties and the
# first-page thumbnail (a small picture of the unredacted page). Dropping the
# relationship drops the part when the package is saved.
_METADATA_RELATIONSHIPS = frozenset(
    {RT.EXTENDED_PROPERTIES, RT.CUSTOM_PROPERTIES, RT.THUMBNAIL}
)
_CORE_TEXT_FIELDS = (
    "author",
    "category",
    "comments",
    "content_status",
    "identifier",
    "keywords",
    "language",
    "last_modified_by",
    "subject",
    "title",
    "version",
)
_NEUTRAL_DATE = datetime(1970, 1, 1)

# python-docx has no class for footnote/endnote parts and keeps them as opaque
# bytes, so nothing here could read or change them. Registering them as plain
# XML parts (python-docx's own extension point) parses them on open and
# serializes them back on save, like a header.
_NOTE_RELATIONSHIPS = (RT.FOOTNOTES, RT.ENDNOTES)
PartFactory.part_type_for.setdefault(CT.WML_FOOTNOTES, XmlPart)
PartFactory.part_type_for.setdefault(CT.WML_ENDNOTES, XmlPart)

# Parts hanging off the main document part that are dropped, not scanned:
# comment text, extra comment data, the reviewer list (people.xml, which names
# everyone who commented or tracked a change), and Custom XML data (a content
# control's bound value, SharePoint fields). Matched on the last path segment
# because the newer ones live under Microsoft's namespaces, not the ISO ones
# python-docx names.
_DROPPED_RELATIONSHIPS = frozenset(
    {
        "comments",
        "commentsExtended",
        "commentsIds",
        "commentsExtensible",
        "people",
        "customXml",
    }
)


def _table_paragraphs(table: Table) -> list[Paragraph]:
    """Return every paragraph in a table's cells, recursing into nested tables."""
    paragraphs: list[Paragraph] = []
    for row in table.rows:
        for cell in row.cells:
            paragraphs.extend(cell.paragraphs)
            for nested_table in cell.tables:
                paragraphs.extend(_table_paragraphs(nested_table))
    return paragraphs


_R_ID = qn("r:id")
_HYPERLINK = qn("w:hyperlink")
_FLD_SIMPLE = qn("w:fldSimple")
_INSTR = qn("w:instr")
_INSTR_TEXT = qn("w:instrText")
_FLD_CHAR = qn("w:fldChar")
_FLD_CHAR_TYPE = qn("w:fldCharType")


def _unwrap(element: BaseOxmlElement) -> None:
    """Replace ``element`` with its own children, in place."""
    parent = element.getparent()
    if parent is None:
        return
    index = parent.index(element)
    for offset, child in enumerate(list(element)):
        parent.insert(index + offset, child)
    parent.remove(element)


def _fld_char_type(run: BaseOxmlElement) -> str | None:
    fld_char = run.find(_FLD_CHAR)
    return None if fld_char is None else fld_char.get(_FLD_CHAR_TYPE)


def _remove_complex_field_code(instr_text: BaseOxmlElement) -> None:
    """Drop a ``HYPERLINK`` field's code runs and markers, keeping its result.

    A complex field is sibling runs: ``begin``, code (``instrText``),
    ``separate``, the visible result, ``end``. The result runs stay as plain
    text. If the layout isn't the expected one, blank the code instead, which
    still removes the target.
    """
    run = instr_text.getparent()
    parent = None if run is None else run.getparent()
    if run is None or parent is None:
        instr_text.text = ""
        return
    siblings = list(parent)
    index = siblings.index(run)
    begin = next(
        (i for i in range(index, -1, -1) if _fld_char_type(siblings[i]) == "begin"),
        None,
    )
    separate = next(
        (
            i
            for i in range(index, len(siblings))
            if _fld_char_type(siblings[i]) in {"separate", "end"}
        ),
        None,
    )
    if begin is None or separate is None:
        instr_text.text = ""
        return
    end = next(
        (
            i
            for i in range(separate, len(siblings))
            if _fld_char_type(siblings[i]) == "end"
        ),
        None,
    )
    doomed = siblings[begin : separate + 1]
    if end is not None and end != separate:
        doomed.append(siblings[end])
    for element in doomed:
        parent.remove(element)


def _strip_part_hyperlinks(part: XmlPart) -> int:
    """Strip every hyperlink from one XML part; return external targets removed."""
    external = {r_id for r_id, rel in part.rels.items() if rel.reltype == RT.HYPERLINK}
    root = part.element
    removed = 0
    # Internal (anchor) links are unwrapped too: their runs are just as
    # invisible to ``paragraph.runs``.
    for element in list(root.iter(_HYPERLINK)):
        if element.get(_R_ID) in external:
            removed += 1
        _unwrap(element)
    # Anything else pointing at a hyperlink relationship (a clickable image's
    # ``a:hlinkClick``, say) goes; a dangling r:id would corrupt the file.
    for element in list(root.iter()):
        if element.get(_R_ID) in external:
            removed += 1
            parent = element.getparent()
            if parent is not None:
                parent.remove(element)
    for r_id in external:
        part.rels.pop(r_id)
    for element in list(root.iter(_FLD_SIMPLE)):
        if "HYPERLINK" in (element.get(_INSTR) or "").upper():
            removed += 1
            _unwrap(element)
    for element in list(root.iter(_INSTR_TEXT)):
        if "HYPERLINK" in (element.text or "").upper():
            removed += 1
            _remove_complex_field_code(element)
    return removed


def _xml_parts(document: Document) -> list[XmlPart]:
    """Every parsed XML part: body, headers, footers, notes, comments, styles."""
    return [p for p in document.part.package.iter_parts() if isinstance(p, XmlPart)]


def _strip_hyperlinks(document: Document) -> int:
    """Strip hyperlinks from every XML part (body, headers, footers, notes)."""
    return sum(_strip_part_hyperlinks(part) for part in _xml_parts(document))


# Accepting a tracked change: an insertion's (or a move's new location's)
# content stays as ordinary content.
_REVISION_UNWRAP = tuple(qn(tag) for tag in ("w:ins", "w:moveTo"))
# Everything else that records a revision goes: deleted and moved-away text,
# move range markers, and formatting-change records (they keep the old
# formatting). Every one of these carries a ``w:author``. Stray ``delText``
# outside a ``w:del`` is dropped too: ``run.text`` never reads it.
_REVISION_REMOVE = tuple(
    qn(tag)
    for tag in (
        "w:del",
        "w:delText",
        "w:delInstrText",
        "w:moveFrom",
        "w:moveFromRangeStart",
        "w:moveFromRangeEnd",
        "w:moveToRangeStart",
        "w:moveToRangeEnd",
        "w:rPrChange",
        "w:pPrChange",
        "w:sectPrChange",
        "w:tblPrChange",
        "w:tblPrExChange",
        "w:tblGridChange",
        "w:trPrChange",
        "w:tcPrChange",
        "w:numberingChange",
        "w:cellIns",
        "w:cellDel",
        "w:cellMerge",
        "w:customXmlInsRangeStart",
        "w:customXmlInsRangeEnd",
        "w:customXmlDelRangeStart",
        "w:customXmlDelRangeEnd",
        "w:customXmlMoveFromRangeStart",
        "w:customXmlMoveFromRangeEnd",
        "w:customXmlMoveToRangeStart",
        "w:customXmlMoveToRangeEnd",
    )
)
_DEL = qn("w:del")
_TR_PR = qn("w:trPr")


def _accept_revisions(part: XmlPart) -> None:
    """Accept every tracked change in one part, leaving no revision markup.

    Done before anything is read, so detection and replacement both see the
    final text, and neither deleted text nor a reviewer's name is saved.
    """
    for element in list(part.element.iter(*_REVISION_UNWRAP, *_REVISION_REMOVE)):
        if element.tag in _REVISION_UNWRAP:
            _unwrap(element)
            continue
        parent = element.getparent()
        if parent is None:
            continue
        row = parent.getparent() if parent.tag == _TR_PR else None
        if element.tag == _DEL and row is not None and row.getparent() is not None:
            row.getparent().remove(row)  # a deleted table row
        else:
            parent.remove(element)


_COMMENT_ANCHORS = tuple(
    qn(tag)
    for tag in ("w:commentRangeStart", "w:commentRangeEnd", "w:commentReference")
)


def _remove_comment_anchors(part: XmlPart) -> None:
    """Drop the markers tying text to a comment; the text itself stays."""
    for element in list(part.element.iter(*_COMMENT_ANCHORS)):
        parent = element.getparent()
        if parent is not None:
            parent.remove(element)


def _drop_unscanned_parts(document: Document) -> None:
    """Unlink the comment, reviewer and Custom XML parts; unlinked parts are not saved."""
    rels = document.part.rels
    for r_id in [
        r_id
        for r_id, rel in rels.items()
        if rel.reltype.rsplit("/", 1)[-1] in _DROPPED_RELATIONSHIPS
    ]:
        rels.pop(r_id)


_SDT = qn("w:sdt")
_SDT_CONTENT = qn("w:sdtContent")


def _unwrap_content_controls(part: XmlPart) -> None:
    """Replace every content control with its content, at any level.

    A control (``w:sdt``) can wrap runs, paragraphs, tables, rows or cells,
    and each of those is then out of reach of ``paragraph.runs``,
    ``document.paragraphs``, ``table.rows`` or ``row.cells``. Its properties
    go too: a data binding there would let Word refill the name on open.
    """
    for sdt in list(part.element.iter(_SDT)):
        parent = sdt.getparent()
        if parent is None:
            continue
        content = sdt.find(_SDT_CONTENT)
        index = parent.index(sdt)
        for offset, child in enumerate([] if content is None else list(content)):
            parent.insert(index + offset, child)
        parent.remove(sdt)


_P = qn("w:p")
_TXBX_CONTENT = qn("w:txbxContent")


def _text_box_paragraphs(part: XmlPart) -> list[Paragraph]:
    """Every paragraph inside a text box in one part, tables in the box included.

    Word saves a modern text box twice (the drawing and an older VML copy for
    other readers), and both hold the text, so both are returned.
    """
    return [
        Paragraph(cast(CT_P, p), cast(t.ProvidesStoryPart, part))
        for p in part.element.iter(_P)
        if next(p.iterancestors(_TXBX_CONTENT), None) is not None
    ]


def _note_paragraphs(document: Document) -> list[Paragraph]:
    """Every paragraph in the footnotes and endnotes parts, at any depth.

    Iterating ``w:p`` descendants reaches note tables and nested tables too.
    """
    paragraphs: list[Paragraph] = []
    for rel in document.part.rels.values():
        if rel.reltype not in _NOTE_RELATIONSHIPS:
            continue
        part = rel.target_part
        if not isinstance(part, XmlPart):
            # Registration above should make this impossible; refuse rather
            # than hand back a file whose notes were never read.
            raise UnreadableFileError
        paragraphs.extend(
            Paragraph(cast(CT_P, p), cast(t.ProvidesStoryPart, part))
            for p in part.element.iter(_P)
        )
    return paragraphs


def _collect_paragraphs(document: Document) -> list[Paragraph]:
    """Enumerate every paragraph: body, tables, headers/footers, foot/endnotes.

    Every section's default, first-page and even-page header and footer is
    visited. Headers/footers linked across sections (``is_linked_to_previous``)
    share the same underlying part, so each distinct part is only visited once
    (tracked by ``id(part)``) to avoid scanning/replacing the same text twice.
    Footnote and endnote paragraphs are read at any depth (including tables
    and text boxes). Text boxes in the body, headers and footers are read too.

    Tracked changes, comments and content controls never reach here: all are
    dealt with on open (see the module docstring).

    Known limitation: text inside SmartArt, charts and embedded objects lives
    in other parts and is not scanned - mirrors the PDF flow's "only the
    selectable text layer is processed" limitation.
    """
    paragraphs = list(document.paragraphs)
    for table in document.tables:
        paragraphs.extend(_table_paragraphs(table))
    paragraphs.extend(_text_box_paragraphs(document.part))

    seen_part_ids: set[int] = set()
    for section in document.sections:
        for header_or_footer in (
            section.header,
            section.first_page_header,
            section.even_page_header,
            section.footer,
            section.first_page_footer,
            section.even_page_footer,
        ):
            # A linked one has no part of its own: its text is the prior
            # section's part, visited there. Touching ``.part`` or
            # ``.paragraphs`` here would add an empty part to the output.
            if header_or_footer.is_linked_to_previous:
                continue
            part_id = id(header_or_footer.part)
            if part_id in seen_part_ids:
                continue
            seen_part_ids.add(part_id)
            paragraphs.extend(header_or_footer.paragraphs)
            for table in header_or_footer.tables:
                paragraphs.extend(_table_paragraphs(table))
            paragraphs.extend(_text_box_paragraphs(header_or_footer.part))
    paragraphs.extend(_note_paragraphs(document))
    return paragraphs


class PythonDocxDocument:
    """A single open Word document being pseudonymized paragraph by paragraph."""

    def __init__(self, document: Document) -> None:
        """Wrap an already-open python-docx ``Document`` and index its blocks.

        Tracked changes are accepted, comments removed, content controls
        unwrapped and hyperlinks stripped first, so the blocks hold the
        document's final, visible text.
        """
        self._document = document
        for part in _xml_parts(document):
            _accept_revisions(part)
            _remove_comment_anchors(part)
            _unwrap_content_controls(part)
        _drop_unscanned_parts(document)
        self._removed_links = _strip_hyperlinks(document)
        self._paragraphs = _collect_paragraphs(document)

    @classmethod
    def open(cls, source: object) -> PythonDocxDocument:
        """Open a .docx from bytes or a readable file-like object.

        Raises :class:`UnreadableFileError` for a corrupted document or one
        renamed to ``.docx`` without really being one - python-docx raises
        ``BadZipFile`` when the bytes aren't a zip at all, and ``KeyError``
        when they're a zip but missing the docx package parts.
        """
        data = source.read() if hasattr(source, "read") else source
        # `source` is deliberately typed as `object` at the port boundary (it
        # may be raw bytes or any file-like object, e.g. the BytesIO the web
        # API wraps an upload in) - the actual runtime contract (bytes in, either way)
        # isn't expressible there without narrowing the port itself.
        try:
            return cls(open_docx(BytesIO(cast(bytes, data))))
        except (zipfile.BadZipFile, KeyError) as e:
            raise UnreadableFileError from e

    @property
    def block_count(self) -> int:
        """Total number of paragraph blocks."""
        return len(self._paragraphs)

    def block_text(self, block_index: int) -> str:
        """Return the flattened text (all runs concatenated) of one block."""
        return "".join(run.text for run in self._paragraphs[block_index].runs)

    def replace_block_text(
        self, block_index: int, replacements: list[tuple[Span, str]]
    ) -> None:
        """Splice each ``(span, pseudonym)`` into the block's runs in place.

        Spans are offsets into ``block_text(block_index)`` (the original,
        pre-replacement text). Replacements are applied right-to-left (like
        the domain's ``apply_replacements``) so an earlier span's offsets stay
        valid while a later one is rewritten. For a span crossing more than
        one run, the pseudonym is inserted once, in the run where the span
        starts (taking that run's formatting); any other run's overlapping
        portion is blanked, and text outside every span keeps its own run and
        formatting untouched.
        """
        runs = self._paragraphs[block_index].runs
        if not runs:
            return
        texts = [run.text for run in runs]
        starts: list[int] = []
        position = 0
        for text in texts:
            starts.append(position)
            position += len(text)
        lengths = [len(text) for text in texts]

        ordered = sorted(replacements, key=lambda item: item[0].start, reverse=True)
        for span, pseudonym in ordered:
            inserted = False
            for i in range(len(runs)):
                run_start = starts[i]
                run_end = run_start + lengths[i]
                overlap_start = max(span.start, run_start)
                overlap_end = min(span.end, run_end)
                if overlap_start >= overlap_end:
                    continue
                local_start = overlap_start - run_start
                local_end = overlap_end - run_start
                replacement_text = pseudonym if not inserted else ""
                texts[i] = (
                    texts[i][:local_start] + replacement_text + texts[i][local_end:]
                )
                inserted = True

        for run, text in zip(runs, texts):
            if run.text != text:
                run.text = text

    def remove_external_links(self) -> int:
        """Return how many link targets were stripped (done on open)."""
        return self._removed_links

    def to_bytes(self) -> bytes:
        """Render the pseudonymized document to bytes."""
        self._strip_metadata()
        output = BytesIO()
        self._document.save(output)
        return output.getvalue()

    def _strip_metadata(self) -> None:
        """Blank the document properties and drop the parts that describe the author.

        Author, last-modified-by, title and the rest of the core properties are
        emptied and the dates set to a neutral one; app properties, custom
        properties and the thumbnail are removed. The text is untouched.
        """
        core = self._document.core_properties
        for field in _CORE_TEXT_FIELDS:
            setattr(core, field, "")
        core.created = core.modified = core.last_printed = _NEUTRAL_DATE
        core.revision = 1
        rels = self._document.part.package.rels
        for rel_id in [
            rel_id
            for rel_id, rel in rels.items()
            if rel.reltype in _METADATA_RELATIONSHIPS
        ]:
            rels.pop(rel_id)

    def close(self) -> None:
        """Release underlying resources (no-op: python-docx holds nothing open)."""
