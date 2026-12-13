
from typing import Any


def verify_shipment(
    expected_items: list[dict[str, Any]],
    received_items: list[dict[str, Any]],
    seal_intact: bool | None = None,
) -> dict[str, Any]:
    """
    Compare supplier purchase-order items with received package labels.

    Each item should contain:
    sku, size, colour, quantity.
    """

    discrepancies = []

    expected = {
        item["sku"]: item
        for item in expected_items
    }

    received = {
        item["sku"]: item
        for item in received_items
    }

    for sku, expected_item in expected.items():
        received_item = received.get(sku)

        if received_item is None:
            discrepancies.append({
                "sku": sku,
                "issue": "SKU_NOT_RECEIVED",
            })
            continue

        for field in ("size", "colour", "quantity"):
            if expected_item.get(field) != received_item.get(field):
                discrepancies.append({
                    "sku": sku,
                    "issue": f"{field.upper()}_MISMATCH",
                    "expected": expected_item.get(field),
                    "received": received_item.get(field),
                })

    for sku in received:
        if sku not in expected:
            discrepancies.append({
                "sku": sku,
                "issue": "UNEXPECTED_SKU",
            })

    if discrepancies:
        status = "MISMATCH"
    elif seal_intact is False:
        status = "SUSPICIOUS"
    elif seal_intact is None:
        status = "SUSPICIOUS"
    else:
        status = "VERIFIED"

    return {
        "status": status,
        "discrepancies": discrepancies,
        "inventory_release_allowed": status == "VERIFIED",
        "requires_manual_inspection": status != "VERIFIED",
    }
