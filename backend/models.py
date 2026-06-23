from pydantic import BaseModel


class LineItem(BaseModel):
    quantity: float | None = None
    description: str | None = None
    value: float | None = None
    hts_code: str | None = None


class ShippingDocument(BaseModel):
    bill_of_lading_number: str | None = None
    invoice_number: str | None = None
    shipper_name: str | None = None
    shipper_address: str | None = None
    consignee_name: str | None = None
    consignee_address: str | None = None
    line_items: list[LineItem] = []
    total_value_of_goods: float | None = None
