
from typing import TypedDict, Any, Optional


class InventoryState(TypedDict, total=False):
    message: str
    phone: str
    product_query: str
    variant_id: int
    store_id: int
    quantity: int
    result: Any
    error: str


class ExchangeState(TypedDict, total=False):
    message: str
    order_code: str
    phone: str
    original_variant_id: int
    replacement_variant_id: int
    replacement_store_id: int
    quantity: int
    result: Any
    error: str


class PickupState(TypedDict, total=False):
    message: str
    order_code: str
    phone: str
    parking_bay: str
    vehicle: str
    scanned_items: list
    expected_items: list
    result: Any
    error: str


class ShipmentState(TypedDict, total=False):
    message: str
    phone: Optional[str]
    shipment_id: int
    purchase_order_id: int
    supplier_id: int
    expected_items: list
    received_items: list
    verification_status: str
    discrepancies: list
    result: Any
    error: str


class SupervisorState(TypedDict, total=False):
    message: str
    phone: Optional[str]
    intent: str
    response: Any
