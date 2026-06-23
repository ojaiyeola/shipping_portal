from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import BinaryIO

import pdfplumber

from models import LineItem, ShippingDocument
from confidence import calculate_confidence_score

# ---------------------------------------------------------------------------
# Provenance — where each extracted value came from on the page
# ---------------------------------------------------------------------------

BBox = tuple[float, float, float, float]  # x0, top, x1, bottom (pdfplumber coords)


@dataclass
class FieldMatch:
    value: str | float | None
    page: int
    bbox: BBox


@dataclass
class ParseResult:
    shipping: ShippingDocument
    confidence_score: float
    matches: dict[str, FieldMatch | list[FieldMatch]] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Label / value regex patterns (case-insensitive)
# ---------------------------------------------------------------------------

BOL_PATTERNS = [
    re.compile(r"\bB/L\s*[:\s#-]*([A-Z0-9][A-Z0-9\-/]+)", re.IGNORECASE),
]

INVOICE_PATTERNS = [
    re.compile(
        r"invoice\s*(?:no\.?|number|#)?\s*[:\s#-]*([A-Z0-9][A-Z0-9\-/]+)",
        re.IGNORECASE,
    ),
]

TOTAL_VALUE_PATTERNS = [
    re.compile(
        r"total\s*(?:value|amount|goods|invoice)?\s*[:\s$]*([\d,]+\.?\d*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"invoice\s+total\s*[:\s$]*([\d,]+\.?\d*)",
        re.IGNORECASE,
    ),
]

HTS_PATTERN = re.compile(r"\b(\d{4}\.?\d{2}\.?\d{2,4})\b")
MONEY_PATTERN = re.compile(r"^\$?([\d,]+\.?\d*)$")
QTY_PATTERN = re.compile(r"^([\d,]+\.?\d*)$")

SECTION_STOP = re.compile(
    r"^(shipper|consignee|notify|bill\s+of\s+lading|invoice|description|"
    r"marks|packages|container|freight|total|line\s+items?)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Page helpers — words, lines, bboxes
# ---------------------------------------------------------------------------


@dataclass
class Word:
    text: str
    page: int
    x0: float
    top: float
    x1: float
    bottom: float


@dataclass
class Line:
    text: str
    page: int
    words: list[Word]
    bbox: BBox


def _union_bbox(boxes: list[BBox]) -> BBox:
    if not boxes:
        return (0.0, 0.0, 0.0, 0.0)
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _word_bbox(w: Word) -> BBox:
    return (w.x0, w.top, w.x1, w.bottom)


def _extract_page_words(page: pdfplumber.page.Page, page_index: int) -> list[Word]:
    raw = page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=False)
    return [
        Word(
            text=w["text"],
            page=page_index,
            x0=w["x0"],
            top=w["top"],
            x1=w["x1"],
            bottom=w["bottom"],
        )
        for w in raw
    ]


def _group_words_into_lines(words: list[Word], y_tolerance: float = 5.0) -> list[Line]:
    if not words:
        return []

    sorted_words = sorted(words, key=lambda w: (w.top, w.x0))
    lines: list[list[Word]] = []
    current_line: list[Word] = [sorted_words[0]]

    for word in sorted_words[1:]:
        ref_top = current_line[0].top
        if abs(word.top - ref_top) <= y_tolerance:
            current_line.append(word)
        else:
            lines.append(current_line)
            current_line = [word]
    lines.append(current_line)

    result: list[Line] = []
    for line_words in lines:
        ordered = sorted(line_words, key=lambda w: w.x0)
        text = " ".join(w.text for w in ordered)
        page = ordered[0].page
        bbox = _union_bbox([_word_bbox(w) for w in ordered])
        result.append(Line(text=text, page=page, words=ordered, bbox=bbox))

    return result


def _bbox_for_text_span(line: Line, start: int, end: int) -> BBox:
    """Map a character span within line.text to a union of word bboxes."""
    offset = 0
    boxes: list[BBox] = []
    for word in line.words:
        word_start = offset
        word_end = offset + len(word.text)
        if word_end > start and word_start < end:
            boxes.append(_word_bbox(word))
        offset = word_end + 1  # account for space separator
    return _union_bbox(boxes) if boxes else line.bbox


def _first_pattern_match(
    lines: list[Line], patterns: list[re.Pattern[str]], group: int = 1
) -> FieldMatch | None:
    for line in lines:
        for pattern in patterns:
            match = pattern.search(line.text)
            if match:
                value = match.group(group).strip()
                bbox = _bbox_for_text_span(line, match.start(group), match.end(group))
                return FieldMatch(value=value, page=line.page, bbox=bbox)
    return None


def _extract_address_block(
    lines: list[Line], label: str
) -> tuple[str | None, str | None, FieldMatch | None, FieldMatch | None]:
    """
    Find a section labelled ``shipper`` or ``consignee`` and return
    (name, address, name_match, address_match).
    """
    label_re = re.compile(rf"^{label}\s*[:\s]?(.*)$", re.IGNORECASE)
    start_idx: int | None = None
    inline_name: str | None = None
    inline_match: FieldMatch | None = None

    for i, line in enumerate(lines):
        m = label_re.match(line.text.strip())
        if m:
            start_idx = i
            remainder = m.group(1).strip()
            if remainder:
                inline_name = remainder
                inline_match = FieldMatch(
                    value=remainder,
                    page=line.page,
                    bbox=_bbox_for_text_span(line, m.start(1), m.end(1)),
                )
            break

    if start_idx is None:
        return None, None, None, None

    block_lines: list[Line] = []
    for line in lines[start_idx + 1 :]:
        stripped = line.text.strip()
        if not stripped:
            if block_lines:
                break
            continue
        if SECTION_STOP.match(stripped):
            break
        block_lines.append(line)

    if not block_lines and not inline_name:
        return None, None, inline_match, None

    if inline_name and not block_lines:
        return inline_name, None, inline_match, None

    name_line = block_lines[0]
    name = inline_name or name_line.text.strip()
    name_match = inline_match or FieldMatch(
        value=name, page=name_line.page, bbox=name_line.bbox
    )

    if len(block_lines) <= 1 and inline_name:
        return name, None, name_match, None

    address_lines = block_lines if inline_name else block_lines[1:]
    if not address_lines:
        return name, None, name_match, None

    address = "\n".join(l.text.strip() for l in address_lines)
    address_bbox = _union_bbox([l.bbox for l in address_lines])
    address_match = FieldMatch(
        value=address,
        page=address_lines[0].page,
        bbox=address_bbox,
    )
    return name, address, name_match, address_match


def _parse_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", ""))
    except ValueError:
        return None


def _extract_line_items(pdf: pdfplumber.PDF) -> tuple[list[LineItem], list[FieldMatch]]:
    items: list[LineItem] = []
    matches: list[FieldMatch] = []

    for page_index, page in enumerate(pdf.pages):
        tables = page.extract_tables() or []
        for table in tables:
            if not table or len(table) < 2:
                continue

            header_row = [str(c or "").lower() for c in table[0]]
            if not any(
                kw in " ".join(header_row)
                for kw in (
                    "qty",
                    "quantity",
                    "ship qty",
                    "description",
                    "value",
                    "hts",
                    "amount",
                )
            ):
                continue

            col_map = _map_table_columns(header_row)
            if "description" not in col_map:
                continue

            data_rows = table[2:] if len(table) > 2 else table[1:]
            for row in data_rows:
                if not row or all(not c for c in row):
                    continue
                item = _row_to_line_item(row, col_map)
                if item.description or item.quantity or item.value or item.hts_code:
                    items.append(item)
                    matches.append(
                        FieldMatch(
                            value=item.description or "",
                            page=page_index,
                            bbox=(0.0, 0.0, page.width, page.height),
                        )
                    )

    return items, matches


def _map_table_columns(header_row: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for idx, cell in enumerate(header_row):
        if any(k in cell for k in ("ship qty", "qty", "quantity")):
            mapping["quantity"] = idx
        elif "description" in cell or "commodity" in cell or "goods" in cell:
            mapping["description"] = idx
        elif any(k in cell for k in ("value", "amount", "price")):
            mapping["value"] = idx
        elif "hts" in cell or "hs" in cell or "tariff" in cell:
            mapping["hts_code"] = idx
    return mapping


def _row_to_line_item(row: list, col_map: dict[str, int]) -> LineItem:
    def cell(key: str) -> str:
        idx = col_map.get(key)
        if idx is None or idx >= len(row):
            return ""
        return str(row[idx] or "").strip()

    qty_raw = cell("quantity")
    value_raw = cell("value")
    hts_raw = cell("hts_code")

    quantity = None
    if qty_raw:
        m = QTY_PATTERN.match(qty_raw.replace(",", ""))
        if m:
            quantity = _parse_float(m.group(1))

    value = None
    if value_raw:
        m = MONEY_PATTERN.match(value_raw.replace(",", ""))
        if m:
            value = _parse_float(m.group(1))

    hts_code = None
    if hts_raw:
        m = HTS_PATTERN.search(hts_raw)
        if m:
            hts_code = m.group(1)

    return LineItem(
        quantity=quantity,
        description=cell("description") or None,
        value=value,
        hts_code=hts_code,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def parse_pdf(source: bytes | BinaryIO | str) -> ParseResult:
    """
    Open a PDF with pdfplumber, iterate pages, extract words/lines with
    bboxes, and scan text for common shipping-document field patterns.
    """
    if isinstance(source, str):
        with open(source, "rb") as f:
            return parse_pdf(f)

    stream: BinaryIO = io.BytesIO(source) if isinstance(source, bytes) else source

    all_words: list[Word] = []
    all_lines: list[Line] = []

    with pdfplumber.open(stream) as pdf:
        for page_index, page in enumerate(pdf.pages):
            page_words = _extract_page_words(page, page_index)
            all_words.extend(page_words)
            all_lines.extend(_group_words_into_lines(page_words))

        bol_match = _first_pattern_match(all_lines, BOL_PATTERNS)
        invoice_match = _first_pattern_match(all_lines, INVOICE_PATTERNS)
        total_match = _first_pattern_match(all_lines, TOTAL_VALUE_PATTERNS)

        shipper_name, shipper_address, shipper_name_match, shipper_addr_match = (
            _extract_address_block(all_lines, "shipper")
        )
        consignee_name, consignee_address, consignee_name_match, consignee_addr_match = (
            _extract_address_block(all_lines, "consignee")
        )

        line_items, line_item_matches = _extract_line_items(pdf)

    total_value: float | None = None
    if total_match and isinstance(total_match.value, str):
        total_value = _parse_float(total_match.value)

    shipping = ShippingDocument(
        bill_of_lading_number=(
            str(bol_match.value) if bol_match else None
        ),
        invoice_number=(
            str(invoice_match.value) if invoice_match else None
        ),
        shipper_name=shipper_name,
        shipper_address=shipper_address,
        consignee_name=consignee_name,
        consignee_address=consignee_address,
        line_items=line_items,
        total_value_of_goods=total_value,
    )

    matches: dict[str, FieldMatch | list[FieldMatch]] = {}
    if bol_match:
        matches["bill_of_lading_number"] = bol_match
    if invoice_match:
        matches["invoice_number"] = invoice_match
    if total_match:
        matches["total_value_of_goods"] = total_match
    if shipper_name_match:
        matches["shipper_name"] = shipper_name_match
    if shipper_addr_match:
        matches["shipper_address"] = shipper_addr_match
    if consignee_name_match:
        matches["consignee_name"] = consignee_name_match
    if consignee_addr_match:
        matches["consignee_address"] = consignee_addr_match
    if line_item_matches:
        matches["line_items"] = line_item_matches

    confidence_score = calculate_confidence_score(shipping)

    return ParseResult(
        shipping=shipping,
        confidence_score=confidence_score,
        matches=matches,
    )
