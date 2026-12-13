
from backend.database import SessionLocal
from backend.models import Store, ProductVariant, RetailOrder, OrderLine

DEMO_ORDERS = [
    {
        "code": "DEMO-PACK-001",
        "phone": "9000000001",
        "items": [("TS-BLK-M-001", 2), ("TS-WHT-M-001", 1)],
    },
    {
        "code": "DEMO-PACK-002",
        "phone": "9000000002",
        "items": [("TS-BLK-L-001", 1)],
    },
    {
        "code": "DEMO-PACK-003",
        "phone": "9000000003",
        "items": [("TS-BLK-M-001", 1), ("TS-BLK-L-001", 2)],
    },
]

db = SessionLocal()

try:
    store = db.query(Store).filter(
        Store.name == "Demo Retail Store"
    ).first()

    if not store:
        raise RuntimeError("Demo Retail Store not found")

    created = 0

    for data in DEMO_ORDERS:
        existing = db.query(RetailOrder).filter(
            RetailOrder.order_code == data["code"]
        ).first()

        if existing:
            print(f"Already exists: {data['code']}")
            continue

        order = RetailOrder(
            order_code=data["code"],
            customer_phone=data["phone"],
            store_id=store.id,
            status="ready_for_pickup",
        )

        for sku, quantity in data["items"]:
            variant = db.query(ProductVariant).filter(
                ProductVariant.sku == sku
            ).first()

            if not variant:
                raise RuntimeError(f"Variant not found: {sku}")

            order.lines.append(
                OrderLine(
                    variant_id=variant.id,
                    sku=variant.sku,
                    quantity=quantity,
                )
            )

        db.add(order)
        created += 1

    db.commit()
    print(f"Demo orders created: {created}")
    print("Demo order codes:")
    for data in DEMO_ORDERS:
        print(data["code"])

except Exception:
    db.rollback()
    raise
finally:
    db.close()
