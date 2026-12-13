
import json

from sqlalchemy.orm import Session

from backend.models import (
    Supplier,
    PurchaseOrder,
    PurchaseOrderItem,
    SupplierShipment,
    ShipmentItem,
    ReceivingRecord,
    ProductVariant,
    Inventory,
)


def create_supplier(db: Session, name: str, contact_email=None):
    name = name.strip()
    if not name:
        raise ValueError("Supplier name is required.")

    supplier = Supplier(name=name, contact_email=contact_email)
    db.add(supplier)
    db.commit()
    db.refresh(supplier)

    return {"id": supplier.id, "name": supplier.name}


def create_purchase_order(
    db: Session,
    po_number: str,
    supplier_id: int,
    store_id: int,
    items: list,
):
    if not po_number.strip() or not items:
        raise ValueError("PO number and at least one item are required.")

    if db.query(PurchaseOrder).filter_by(po_number=po_number).first():
        raise ValueError("Purchase order number already exists.")

    supplier = db.get(Supplier, supplier_id)
    if not supplier or not supplier.active:
        raise ValueError("Active supplier not found.")

    from backend.models import Store
    store = db.get(Store, store_id)
    if not store or not store.active:
        raise ValueError("Active store not found.")

    validated = []
    for item in items:
        sku = str(item.get("sku", "")).strip()
        quantity = item.get("expected_quantity")

        if not sku or type(quantity) is not int or quantity <= 0:
            raise ValueError("Each PO item needs a SKU and positive integer quantity.")

        variants = db.query(ProductVariant).filter_by(sku=sku).all()
        if len(variants) != 1:
            raise ValueError(f"SKU '{sku}' is unknown or ambiguous.")

        validated.append((variants[0].id, sku, quantity))

    po = PurchaseOrder(
        po_number=po_number.strip(),
        supplier_id=supplier_id,
        store_id=store_id,
        status="open",
    )
    db.add(po)
    db.flush()

    for variant_id, sku, quantity in validated:
        db.add(PurchaseOrderItem(
            purchase_order_id=po.id,
            variant_id=variant_id,
            sku=sku,
            expected_quantity=quantity,
        ))

    db.commit()
    db.refresh(po)

    return {"id": po.id, "po_number": po.po_number, "status": po.status}


def create_shipment(
    db: Session,
    shipment_reference: str,
    purchase_order_id: int,
    items: list,
):
    shipment_reference = shipment_reference.strip()
    if not shipment_reference or not items:
        raise ValueError("Shipment reference and received items are required.")

    if db.query(SupplierShipment).filter_by(
        shipment_reference=shipment_reference
    ).first():
        raise ValueError("Shipment reference already exists.")

    po = db.get(PurchaseOrder, purchase_order_id)
    if not po or po.status not in ("open", "partially_received"):
        raise ValueError("Purchase order not found or not open.")

    validated = []
    for item in items:
        sku = str(item.get("sku", "")).strip()
        received = item.get("received_quantity")
        damaged = item.get("damaged_quantity", 0)

        if (
            not sku
            or type(received) is not int
            or type(damaged) is not int
            or received <= 0
            or damaged < 0
            or damaged > received
        ):
            raise ValueError(
                "Each shipment item needs a SKU, positive received quantity, "
                "and damaged quantity between zero and received quantity."
            )

        po_items = db.query(PurchaseOrderItem).filter_by(
            purchase_order_id=purchase_order_id,
            sku=sku,
        ).all()

        variants = db.query(ProductVariant).filter_by(sku=sku).all()

        if len(po_items) != 1 or len(variants) != 1:
            raise ValueError(
                f"SKU '{sku}' must match exactly one PO line and one product variant."
            )

        if po_items[0].variant_id != variants[0].id:
            raise ValueError(f"SKU '{sku}' does not match the PO variant.")

        validated.append((variants[0].id, sku, received, damaged))

    shipment = SupplierShipment(
        shipment_reference=shipment_reference,
        purchase_order_id=purchase_order_id,
        status="pending",
    )
    db.add(shipment)
    db.flush()

    for variant_id, sku, received, damaged in validated:
        db.add(ShipmentItem(
            shipment_id=shipment.id,
            variant_id=variant_id,
            sku=sku,
            received_quantity=received,
            damaged_quantity=damaged,
        ))

    db.commit()
    db.refresh(shipment)

    return {"id": shipment.id, "status": shipment.status}


def verify_shipment(db: Session, shipment_id: int):
    shipment = db.get(SupplierShipment, shipment_id)
    if not shipment:
        raise ValueError("Shipment not found.")

    if shipment.status == "received":
        raise ValueError("Shipment has already been received.")

    po = db.get(PurchaseOrder, shipment.purchase_order_id)

    expected = {}
    for line in db.query(PurchaseOrderItem).filter_by(
        purchase_order_id=po.id
    ).all():
        expected[line.sku] = expected.get(line.sku, 0) + line.expected_quantity

    actual = {}
    for line in db.query(ShipmentItem).filter_by(
        shipment_id=shipment.id
    ).all():
        if line.sku in actual:
            actual[line.sku]["received"] += line.received_quantity
            actual[line.sku]["damaged"] += line.damaged_quantity
        else:
            actual[line.sku] = {
                "received": line.received_quantity,
                "damaged": line.damaged_quantity,
            }

    discrepancies = []

    for sku in sorted(set(expected) | set(actual)):
        expected_qty = expected.get(sku, 0)
        received_qty = actual.get(sku, {}).get("received", 0)
        damaged_qty = actual.get(sku, {}).get("damaged", 0)
        good_qty = received_qty - damaged_qty

        if sku not in expected:
            discrepancies.append({
                "sku": sku,
                "type": "UNEXPECTED_SKU",
                "expected": 0,
                "received": received_qty,
                "damaged": damaged_qty,
            })
        if received_qty < expected_qty:
            discrepancies.append({
                "sku": sku,
                "type": "SHORTAGE",
                "expected": expected_qty,
                "received": received_qty,
            })
        elif received_qty > expected_qty:
            discrepancies.append({
                "sku": sku,
                "type": "EXCESS",
                "expected": expected_qty,
                "received": received_qty,
            })
        if damaged_qty:
            discrepancies.append({
                "sku": sku,
                "type": "DAMAGED",
                "damaged": damaged_qty,
                "good_quantity": good_qty,
            })

    shipment.discrepancies_json = json.dumps(discrepancies)
    shipment.status = "verified" if not discrepancies else "discrepancy"
    from backend.models import utc_now
    shipment.verified_at = utc_now()

    db.commit()

    return {
        "shipment_id": shipment.id,
        "status": shipment.status,
        "discrepancies": discrepancies,
        "can_receive": shipment.status == "verified",
    }


def receive_shipment(db: Session, shipment_id: int, idempotency_key: str):
    if not idempotency_key or not idempotency_key.strip():
        raise ValueError("Idempotency key is required.")

    shipment = db.query(SupplierShipment).filter_by(
        id=shipment_id
    ).with_for_update().first()

    if not shipment:
        raise ValueError("Shipment not found.")

    if shipment.status == "received":
        raise ValueError("Shipment has already been received.")

    if shipment.status != "verified":
        raise ValueError(
            "Shipment must pass verification before receiving. "
            "Resolve discrepancies first."
        )

    if db.query(ReceivingRecord).filter_by(
        idempotency_key=idempotency_key
    ).first():
        raise ValueError("This receiving request has already been processed.")

    po = db.get(PurchaseOrder, shipment.purchase_order_id)
    received_lines = db.query(ShipmentItem).filter_by(
        shipment_id=shipment.id
    ).all()

    updates = []
    for line in received_lines:
        good_quantity = line.received_quantity - line.damaged_quantity
        if good_quantity <= 0:
            continue

        rows = db.query(Inventory).filter_by(
            store_id=po.store_id,
            variant_id=line.variant_id,
        ).with_for_update().all()

        if len(rows) > 1:
            raise ValueError(
                f"Duplicate inventory rows for SKU {line.sku}; receiving blocked."
            )

        if len(rows) == 0:
            inventory = Inventory(
                store_id=po.store_id,
                variant_id=line.variant_id,
                on_hand=good_quantity,
                reserved=0,
            )
            updates.append((None, inventory, line.sku, good_quantity))
        else:
            inventory = rows[0]
            updates.append((inventory, None, line.sku, good_quantity))

    try:
        for existing, new_row, sku, quantity in updates:
            if existing is not None:
                existing.on_hand += quantity
            else:
                db.add(new_row)

        from backend.models import utc_now
        shipment.status = "received"
        shipment.received_at = utc_now()

        db.add(ReceivingRecord(
            shipment_id=shipment.id,
            idempotency_key=idempotency_key.strip(),
        ))

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "shipment_id": shipment.id,
        "status": "received",
        "inventory_updates": [
            {"sku": sku, "quantity_added": quantity}
            for _, _, sku, quantity in updates
        ],
    }
