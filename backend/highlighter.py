from __future__ import annotations

import io
from typing import TYPE_CHECKING

import fitz  # PyMuPDF

if TYPE_CHECKING:
    from parser import BBox, FieldMatch

# RGB tuples in 0–1 range for PyMuPDF highlight stroke color
FIELD_COLORS: dict[str, tuple[float, float, float]] = {
    "bill_of_lading_number": (1.0, 0.85, 0.2),   # gold
    "invoice_number": (1.0, 0.6, 0.2),            # orange
    "shipper_name": (1.0, 1.0, 0.4),              # yellow
    "shipper_address": (1.0, 0.95, 0.55),
    "consignee_name": (0.55, 0.95, 0.55),         # green
    "consignee_address": (0.7, 1.0, 0.7),
    "total_value_of_goods": (1.0, 0.65, 0.35),    # amber
    "line_items": (0.55, 0.75, 1.0),              # blue
}

DEFAULT_COLOR = (0.85, 0.85, 0.85)
HIGHLIGHT_OPACITY = 0.45


def _plumber_bbox_to_rect(bbox: BBox) -> fitz.Rect:
    """pdfplumber and PyMuPDF both use a top-left origin — map directly."""
    x0, top, x1, bottom = bbox
    return fitz.Rect(x0, top, x1, bottom)


def _is_valid_bbox(rect: fitz.Rect, page: fitz.Page) -> bool:
    if rect.is_empty or rect.is_infinite:
        return False
    if rect.width < 2 or rect.height < 2:
        return False

    page_rect = page.rect
    page_area = page_rect.width * page_rect.height
    if page_area <= 0:
        return False

    # Skip placeholder bboxes that span nearly the entire page (e.g. table rows)
    if (rect.width * rect.height) / page_area > 0.85:
        return False

    return True


def _add_highlight(
    page: fitz.Page,
    bbox: BBox,
    color: tuple[float, float, float],
) -> bool:
    rect = _plumber_bbox_to_rect(bbox)
    if not _is_valid_bbox(rect, page):
        return False

    annot = page.add_highlight_annot(rect)
    annot.set_colors(stroke=color)
    annot.set_opacity(HIGHLIGHT_OPACITY)
    annot.update()
    return True


def _iter_matches(
    matches: dict[str, FieldMatch | list[FieldMatch]],
) -> list[tuple[str, FieldMatch]]:
    items: list[tuple[str, FieldMatch]] = []
    for field_name, match in matches.items():
        if isinstance(match, list):
            for m in match:
                items.append((field_name, m))
        else:
            items.append((field_name, match))
    return items


def highlight_pdf(
    pdf_bytes: bytes,
    matches: dict[str, FieldMatch | list[FieldMatch]],
) -> bytes:
    """
    Annotate a PDF with highlight marks at each extracted field location.

    ``matches`` comes from ``ParseResult.matches`` produced by the parser.
    Returns the annotated PDF as bytes.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    try:
        for field_name, match in _iter_matches(matches):
            if match.page < 0 or match.page >= doc.page_count:
                continue

            page = doc[match.page]
            color = FIELD_COLORS.get(field_name, DEFAULT_COLOR)
            _add_highlight(page, match.bbox, color)

        return doc.tobytes()
    finally:
        doc.close()


def highlight_pdf_from_parse_result(pdf_bytes: bytes, parse_result) -> bytes:
    """Convenience wrapper that accepts a ``ParseResult`` directly."""
    return highlight_pdf(pdf_bytes, parse_result.matches)
