from __future__ import annotations

from models import LineItem, ShippingDocument

BASE_SCORE = 100.0
MISSING_FIELD_PENALTY = 7.0


def _is_missing(value: str | float | int | None) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False


def _count_missing_line_item_fields(items: list[LineItem]) -> int:
    if not items:
        return 1

    missing = 0
    for item in items:
        for sub_field in (item.quantity, item.description, item.value, item.hts_code):
            if _is_missing(sub_field):
                missing += 1
    return missing


def calculate_confidence_score(shipping: ShippingDocument) -> float:
    """
    All PDFs start at 100 and lose 7 points for every missing field.

    Top-level scalar fields and each line-item sub-field (quantity, description,
    value, hts_code) count individually. An empty ``line_items`` list counts
    as one missing field.
    """
    missing = 0

    for scalar in (
        shipping.bill_of_lading_number,
        shipping.invoice_number,
        shipping.shipper_name,
        shipping.shipper_address,
        shipping.consignee_name,
        shipping.consignee_address,
        shipping.total_value_of_goods,
    ):
        if _is_missing(scalar):
            missing += 1

    missing += _count_missing_line_item_fields(shipping.line_items)

    score = BASE_SCORE - missing * MISSING_FIELD_PENALTY
    return max(0.0, min(BASE_SCORE, round(score, 1)))
