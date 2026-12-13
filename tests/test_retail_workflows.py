from datetime import timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend.models import Store, Product, ProductVariant, Inventory, RetailOrder, OrderLine
from backend.services import (
    reserve_stock, cancel_stock_hold, arrive, verify_pickup_scan,
    complete_handoff, create_exchange, scan_exchange_qr,
    inspect_exchange_item, complete_exchange,
)


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    db = Session()
    store = Store(name="Test Store", address="Test address", city="Test City",
                  active=True, participates_in_exchanges=True)
    product = Product(name="Test Tee", brand="Test")
    db.add_all([store, product])
    db.flush()
    variants = [
        ProductVariant(product_id=product.id, sku="TEE-M", size="M", colour="Black", barcode="BAR-M"),
        ProductVariant(product_id=product.id, sku="TEE-L", size="L", colour="Black", barcode="BAR-L"),
    ]
    db.add_all(variants)
    db.flush()
    db.add_all([
        Inventory(store_id=store.id, variant_id=variants[0].id, on_hand=10, reserved=0),
        Inventory(store_id=store.id, variant_id=variants[1].id, on_hand=10, reserved=0),
    ])
    db.commit()
    return db, store, variants


def test_reserve_and_cancel_releases_stock():
    db, store, variants = make_session()
    hold = reserve_stock(db, store.id, variants[0].id, 2, "+919999999999", 15)
    inv = db.query(Inventory).filter_by(variant_id=variants[0].id).one()
    assert inv.reserved == 2
    cancelled = cancel_stock_hold(db, hold.id, "+919999999999")
    db.refresh(inv)
    assert cancelled.status == "cancelled"
    assert inv.reserved == 0
    db.close()


def test_reservation_to_pickup_consumes_inventory():
    db, store, variants = make_session()
    hold = reserve_stock(db, store.id, variants[0].id, 2, "+919999999999", 15)
    order = RetailOrder(order_code=hold.hold_code, customer_phone=hold.phone,
                        store_id=store.id, status="ready_for_pickup")
    db.add(order)
    db.flush()
    db.add(OrderLine(order_id=order.id, variant_id=variants[0].id,
                     sku=variants[0].sku, quantity=2))
    db.commit()
    arrive(db, order.order_code, hold.phone, "BAY-1", {})
    result = verify_pickup_scan(db, order.order_code, ["BAR-M", "BAR-M"], "STAFF-1")
    assert result["verified"] is True
    completed = complete_handoff(db, order.order_code, "STAFF-1", True)
    db.refresh(hold)
    inv = db.query(Inventory).filter_by(variant_id=variants[0].id).one()
    assert completed.status == "completed"
    assert hold.status == "converted"
    assert inv.on_hand == 8 and inv.reserved == 0
    db.close()


def test_exchange_qr_inspection_and_completion():
    db, store, variants = make_session()
    order = RetailOrder(order_code="ORD-EXCHANGE", customer_phone="+919999999999",
                        store_id=store.id, status="ready_for_pickup")
    db.add(order)
    db.flush()
    db.add(OrderLine(order_id=order.id, variant_id=variants[0].id,
                     sku=variants[0].sku, quantity=1))
    db.commit()
    exchange, token = create_exchange(
        db, order.order_code, order.customer_phone, store.id,
        [{"original_variant_id": variants[0].id,
          "replacement_variant_id": variants[1].id, "quantity": 1}],
    )
    assert scan_exchange_qr(db, token, "STAFF-1").status == "inspection_pending"
    assert inspect_exchange_item(db, exchange.id, "STAFF-1", True, "Good").status == "accepted"
    assert complete_exchange(db, exchange.id, "STAFF-1", True).status == "completed"
    db.close()
