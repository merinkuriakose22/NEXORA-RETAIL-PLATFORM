
from __future__ import annotations

import hashlib
import json
import secrets

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, func, update
from sqlalchemy.orm import Session, selectinload

from backend.models import (
    Store,
    Inventory,
    ProductVariant,
    RetailOrder,
    Pickup,
    Exchange,
    ExchangeLine,
    StockHold,
    OutboxEvent,
)


# ============================================================
# CONSTANTS
# ============================================================

HOLD_MINUTES = 15
PICKUP_HOLD_MINUTES = 60
EXCHANGE_QR_MINUTES = 30

ACTIVE_HOLD = "active"
EXPIRED_HOLD = "expired"
CANCELLED_HOLD = "cancelled"

ORDER_READY = "ready_for_pickup"
ORDER_COMPLETED = "completed"

PICKUP_ARRIVED = "arrived"
PICKUP_SCANNING = "scanning"
PICKUP_READY = "ready_for_handoff"
PICKUP_COMPLETED = "completed"

EXCHANGE_RESERVED = "reserved"
EXCHANGE_QR_ISSUED = "qr_issued"
EXCHANGE_INSPECTION_PENDING = "inspection_pending"
EXCHANGE_ACCEPTED = "accepted"
EXCHANGE_COMPLETED = "completed"
EXCHANGE_REJECTED = "rejected"
EXCHANGE_EXPIRED = "expired"

ACTIVE_EXCHANGE_STATUSES = (
    EXCHANGE_RESERVED,
    EXCHANGE_QR_ISSUED,
    EXCHANGE_INSPECTION_PENDING,
    EXCHANGE_ACCEPTED,
    EXCHANGE_COMPLETED,
)


# ============================================================
# COMMON HELPERS
# ============================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def require_record(record, message: str):
    if record is None:
        raise ValueError(message)
    return record


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def add_outbox_event(
    db: Session,
    event_type: str,
    aggregate_id: str | int,
    payload: dict[str, Any],
) -> OutboxEvent:
    event = OutboxEvent(
        event_type=event_type,
        aggregate_id=str(aggregate_id),
        payload=json.dumps(payload, default=str),
        created_at=utc_now(),
    )
    db.add(event)
    return event


def get_store(db: Session, store_id: int) -> Store:
    return require_record(
        db.get(Store, store_id),
        "Store not found",
    )


def get_variant(db: Session, variant_id: int) -> ProductVariant:
    return require_record(
        db.get(ProductVariant, variant_id),
        "Product variant not found",
    )


def get_order(db: Session, order_code: str) -> RetailOrder:
    statement = (
        select(RetailOrder)
        .where(RetailOrder.order_code == order_code)
        .options(selectinload(RetailOrder.lines))
    )
    return require_record(
        db.execute(statement).scalar_one_or_none(),
        "Order not found",
    )


def get_inventory_for_update(
    db: Session,
    store_id: int,
    variant_id: int,
) -> Inventory | None:
    statement = (
        select(Inventory)
        .where(
            Inventory.store_id == store_id,
            Inventory.variant_id == variant_id,
        )
        .with_for_update()
    )
    return db.execute(statement).scalar_one_or_none()


def _reserve_inventory(
    db: Session,
    store_id: int,
    variant_id: int,
    quantity: int,
) -> bool:
    if quantity <= 0:
        return False

    result = db.execute(
        update(Inventory)
        .where(
            Inventory.store_id == store_id,
            Inventory.variant_id == variant_id,
            Inventory.on_hand - Inventory.reserved >= quantity,
        )
        .values(reserved=Inventory.reserved + quantity)
    )
    return result.rowcount == 1


def _release_inventory(
    db: Session,
    store_id: int,
    variant_id: int,
    quantity: int,
) -> bool:
    result = db.execute(
        update(Inventory)
        .where(
            Inventory.store_id == store_id,
            Inventory.variant_id == variant_id,
            Inventory.reserved >= quantity,
        )
        .values(reserved=Inventory.reserved - quantity)
    )
    return result.rowcount == 1


def _consume_reserved_inventory(
    db: Session,
    store_id: int,
    variant_id: int,
    quantity: int,
) -> bool:
    result = db.execute(
        update(Inventory)
        .where(
            Inventory.store_id == store_id,
            Inventory.variant_id == variant_id,
            Inventory.on_hand >= quantity,
            Inventory.reserved >= quantity,
        )
        .values(
            on_hand=Inventory.on_hand - quantity,
            reserved=Inventory.reserved - quantity,
        )
    )
    return result.rowcount == 1


def _release_exchange_inventory(
    db: Session,
    exchange: Exchange,
) -> None:
    for line in exchange.lines:
        released = _release_inventory(
            db,
            exchange.replacement_store_id,
            line.replacement_variant_id,
            line.quantity,
        )
        if not released:
            raise RuntimeError(
                "Could not release exchange reservation. "
                "Inventory reservation may be inconsistent."
            )


def _get_previous_exchange_quantities(
    db: Session,
    order_code: str,
) -> dict[int, int]:
    statement = (
        select(Exchange, ExchangeLine)
        .join(
            ExchangeLine,
            ExchangeLine.exchange_id == Exchange.id,
        )
        .where(
            Exchange.original_order_code == order_code,
            Exchange.status.in_(ACTIVE_EXCHANGE_STATUSES),
        )
    )

    results = db.execute(statement).all()
    totals: dict[int, int] = {}

    for exchange, line in results:
        variant_id = line.original_variant_id
        totals[variant_id] = totals.get(variant_id, 0) + line.quantity

    return totals


# ============================================================
# INVENTORY AVAILABILITY
# ============================================================

def get_available_quantity(
    db: Session,
    store_id: int,
    variant_id: int,
) -> int:
    inventory = db.execute(
        select(Inventory).where(
            Inventory.store_id == store_id,
            Inventory.variant_id == variant_id,
        )
    ).scalar_one_or_none()

    if inventory is None:
        return 0

    return max(0, inventory.on_hand - inventory.reserved)


def search_inventory(
    db: Session,
    variant_id: int | None = None,
    city: str | None = None,
) -> list[dict]:
    statement = (
        select(Inventory, Store, ProductVariant)
        .join(Store, Store.id == Inventory.store_id)
        .join(
            ProductVariant,
            ProductVariant.id == Inventory.variant_id,
        )
        .where(
            Inventory.on_hand > Inventory.reserved,
            Store.active.is_(True),
        )
    )

    if variant_id is not None:
        statement = statement.where(
            Inventory.variant_id == variant_id
        )

    if city and city.strip():
        statement = statement.where(
            func.lower(Store.city) == city.strip().lower()
        )

    results = db.execute(statement).all()

    return [
        {
            "store_id": store.id,
            "store_name": store.name,
            "city": store.city,
            "variant_id": variant.id,
            "sku": variant.sku,
            "size": variant.size,
            "colour": variant.colour,
            "quantity_available": max(
                0,
                inventory.on_hand - inventory.reserved,
            ),
        }
        for inventory, store, variant in results
    ]


# ============================================================
# STOCK HOLD EXPIRATION
# ============================================================

def expire_stock_holds(db: Session) -> int:
    """Expire temporary holds, preserving holds for ready pickup orders."""

    now = utc_now()

    try:
        holds = db.execute(
            select(StockHold)
            .where(
                StockHold.status == ACTIVE_HOLD,
                StockHold.expires_at <= now,
            )
            .order_by(StockHold.id.asc())
            .with_for_update()
        ).scalars().all()

        released_count = 0

        for hold in holds:
            linked_order = db.execute(
                select(RetailOrder).where(
                    RetailOrder.order_code == hold.hold_code
                )
            ).scalar_one_or_none()

            if linked_order and linked_order.status == ORDER_READY:
                continue

            released = _release_inventory(
                db,
                hold.store_id,
                hold.variant_id,
                hold.quantity,
            )

            if not released:
                raise RuntimeError(
                    f"Unable to release stock hold {hold.id}"
                )

            hold.status = EXPIRED_HOLD

            add_outbox_event(
                db,
                "stock_hold.expired",
                hold.id,
                {
                    "hold_id": hold.id,
                    "store_id": hold.store_id,
                    "variant_id": hold.variant_id,
                    "quantity": hold.quantity,
                },
            )

            released_count += 1

        db.commit()
        return released_count

    except Exception:
        db.rollback()
        raise


# ============================================================
# CREATE TEMPORARY STOCK HOLD
# ============================================================

def reserve_stock(
    db: Session,
    store_id: int,
    variant_id: int,
    quantity: int,
    verified_mobile_number: str,
    hold_minutes: int = HOLD_MINUTES,
) -> StockHold:

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")

    if not verified_mobile_number:
        raise ValueError("Customer reference is required")

    if not 1 <= hold_minutes <= 30:
        raise ValueError("Hold duration must be between 1 and 30 minutes")

    try:
        store = get_store(db, store_id)

        if not store.active:
            raise ValueError("Store is inactive")

        get_variant(db, variant_id)

        if not _reserve_inventory(
            db,
            store_id,
            variant_id,
            quantity,
        ):
            raise ValueError("Insufficient stock")

        now = utc_now()

        hold = StockHold(
            hold_code=f"H-{secrets.token_hex(6).upper()}",
            store_id=store_id,
            variant_id=variant_id,
            phone=verified_mobile_number,
            quantity=quantity,
            status=ACTIVE_HOLD,
            created_at=now,
            expires_at=now + timedelta(minutes=hold_minutes),
        )

        db.add(hold)
        db.flush()

        add_outbox_event(
            db,
            "stock_hold.created",
            hold.id,
            {
                "hold_id": hold.id,
                "hold_code": hold.hold_code,
                "store_id": store_id,
                "variant_id": variant_id,
                "quantity": quantity,
                "phone": verified_mobile_number,
                "expires_at": hold.expires_at.isoformat(),
            },
        )

        db.commit()
        db.refresh(hold)
        return hold

    except Exception:
        db.rollback()
        raise


# ============================================================
# CANCEL STOCK HOLD
# ============================================================

def cancel_stock_hold(
    db: Session,
    hold_id: int,
    verified_mobile_number: str,
) -> StockHold:

    try:
        hold = db.execute(
            select(StockHold)
            .where(StockHold.id == hold_id)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(hold, "Stock hold not found")

        if hold.phone != verified_mobile_number:
            raise ValueError("You cannot cancel this hold")

        if hold.status != ACTIVE_HOLD:
            raise ValueError("This hold is no longer active")

        if normalize_datetime(hold.expires_at) <= utc_now():
            released = _release_inventory(
                db,
                hold.store_id,
                hold.variant_id,
                hold.quantity,
            )

            if not released:
                raise RuntimeError("Unable to release expired hold")

            hold.status = EXPIRED_HOLD

            add_outbox_event(
                db,
                "stock_hold.expired",
                hold.id,
                {"hold_id": hold.id},
            )

            db.commit()
            db.refresh(hold)
            raise ValueError("This hold has expired")

        released = _release_inventory(
            db,
            hold.store_id,
            hold.variant_id,
            hold.quantity,
        )

        if not released:
            raise RuntimeError("Unable to release stock reservation")

        hold.status = CANCELLED_HOLD

        add_outbox_event(
            db,
            "stock_hold.cancelled",
            hold.id,
            {
                "hold_id": hold.id,
                "store_id": hold.store_id,
                "variant_id": hold.variant_id,
                "quantity": hold.quantity,
            },
        )

        db.commit()
        db.refresh(hold)
        return hold

    except ValueError:
        if db.in_transaction():
            db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


# ============================================================
# EXCHANGE REQUEST
# ============================================================

def create_exchange(
    db: Session,
    order_code: str,
    verified_mobile_number: str,
    replacement_store_id: int,
    items: list[dict],
) -> tuple[Exchange, str]:

    if not items:
        raise ValueError("At least one exchange item is required")

    if len(items) > 10:
        raise ValueError("Too many exchange items")

    try:
        order = get_order(db, order_code)

        if order.customer_phone != verified_mobile_number:
            raise ValueError("Order does not belong to this customer")

        if order.status not in {ORDER_READY, ORDER_COMPLETED}:
            raise ValueError("Order is not eligible for exchange")

        store = get_store(db, replacement_store_id)

        if not store.active:
            raise ValueError("Selected store is inactive")

        if not store.participates_in_exchanges:
            raise ValueError("Selected store does not support exchanges")

        ordered_quantities: dict[int, int] = {}

        for order_line in order.lines:
            variant_id = order_line.variant_id
            ordered_quantities[variant_id] = (
                ordered_quantities.get(variant_id, 0)
                + order_line.quantity
            )

        previously_exchanged = _get_previous_exchange_quantities(
            db,
            order_code,
        )

        requested_originals: dict[int, int] = {}
        normalized_items = []

        for item in items:
            original_variant_id = int(item["original_variant_id"])
            replacement_variant_id = int(item["replacement_variant_id"])
            quantity = int(item["quantity"])

            if quantity <= 0:
                raise ValueError("Exchange quantity must be positive")

            get_variant(db, original_variant_id)
            get_variant(db, replacement_variant_id)

            requested_originals[original_variant_id] = (
                requested_originals.get(original_variant_id, 0)
                + quantity
            )

            normalized_items.append(
                {
                    "original_variant_id": original_variant_id,
                    "replacement_variant_id": replacement_variant_id,
                    "quantity": quantity,
                }
            )

        for variant_id, requested in requested_originals.items():
            remaining = (
                ordered_quantities.get(variant_id, 0)
                - previously_exchanged.get(variant_id, 0)
            )

            if requested > remaining:
                raise ValueError(
                    f"Exchange quantity exceeds remaining eligible "
                    f"quantity for variant {variant_id}"
                )

        required_quantities: dict[int, int] = {}

        for item in normalized_items:
            variant_id = item["replacement_variant_id"]
            required_quantities[variant_id] = (
                required_quantities.get(variant_id, 0)
                + item["quantity"]
            )

        for variant_id in sorted(required_quantities):
            if not _reserve_inventory(
                db,
                replacement_store_id,
                variant_id,
                required_quantities[variant_id],
            ):
                raise ValueError(
                    f"Insufficient replacement stock for variant {variant_id}"
                )

        first_item = normalized_items[0]
        now = utc_now()
        raw_qr_token = secrets.token_urlsafe(32)

        exchange = Exchange(
            exchange_code=f"EX-{secrets.token_hex(6).upper()}",
            original_order_code=order_code,
            original_variant_id=first_item["original_variant_id"],
            replacement_variant_id=first_item["replacement_variant_id"],
            replacement_store_id=replacement_store_id,
            quantity=first_item["quantity"],
            status=EXCHANGE_QR_ISSUED,
            token_hash=hash_token(raw_qr_token),
            token_expires_at=now + timedelta(minutes=EXCHANGE_QR_MINUTES),
            token_used=False,
        )

        db.add(exchange)
        db.flush()

        for item in normalized_items:
            db.add(
                ExchangeLine(
                    exchange_id=exchange.id,
                    original_variant_id=item["original_variant_id"],
                    replacement_variant_id=item["replacement_variant_id"],
                    quantity=item["quantity"],
                )
            )

        add_outbox_event(
            db,
            "exchange.qr_issued",
            exchange.id,
            {
                "exchange_id": exchange.id,
                "exchange_code": exchange.exchange_code,
                "original_order_code": order_code,
                "replacement_store_id": replacement_store_id,
                "items": normalized_items,
            },
        )

        db.commit()
        db.refresh(exchange)

        return exchange, raw_qr_token

    except Exception:
        db.rollback()
        raise


# ============================================================
# EXCHANGE QR SCAN
# ============================================================

def scan_exchange_qr(
    db: Session,
    qr_token: str,
    staff_id: str,
) -> Exchange:

    if not qr_token:
        raise ValueError("QR token is required")

    if not staff_id:
        raise ValueError("Staff ID is required")

    try:
        token_hash = hash_token(qr_token)

        exchange = db.execute(
            select(Exchange)
            .where(Exchange.token_hash == token_hash)
            .options(selectinload(Exchange.lines))
            .with_for_update()
        ).scalar_one_or_none()

        require_record(exchange, "Invalid exchange QR code")

        if exchange.status != EXCHANGE_QR_ISSUED:
            raise ValueError("QR code has already been used or invalidated")

        if exchange.token_used:
            raise ValueError("QR code has already been used")

        if normalize_datetime(exchange.token_expires_at) <= utc_now():
            _release_exchange_inventory(db, exchange)

            exchange.status = EXCHANGE_EXPIRED
            exchange.token_used = True

            add_outbox_event(
                db,
                "exchange.expired",
                exchange.id,
                {"exchange_id": exchange.id},
            )

            db.commit()
            raise ValueError("Exchange QR code has expired")

        exchange.token_used = True
        exchange.status = EXCHANGE_INSPECTION_PENDING

        add_outbox_event(
            db,
            "exchange.qr_scanned",
            exchange.id,
            {
                "exchange_id": exchange.id,
                "staff_id": staff_id,
            },
        )

        db.commit()
        db.refresh(exchange)
        return exchange

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise


# ============================================================
# EXCHANGE INSPECTION
# ============================================================

def inspect_exchange_item(
    db: Session,
    exchange_id: int,
    staff_id: str,
    accepted: bool,
    inspection_notes: str | None = None,
) -> Exchange:

    if not staff_id:
        raise ValueError("Staff ID is required")

    try:
        exchange = db.execute(
            select(Exchange)
            .where(Exchange.id == exchange_id)
            .options(selectinload(Exchange.lines))
            .with_for_update()
        ).scalar_one_or_none()

        require_record(exchange, "Exchange not found")

        if exchange.status != EXCHANGE_INSPECTION_PENDING:
            raise ValueError("Exchange is not awaiting inspection")

        exchange.inspection_notes = inspection_notes
        exchange.inspected_by = staff_id

        if accepted:
            exchange.status = EXCHANGE_ACCEPTED
            event_type = "exchange.item_accepted"
        else:
            _release_exchange_inventory(db, exchange)
            exchange.status = EXCHANGE_REJECTED
            event_type = "exchange.item_rejected"

        add_outbox_event(
            db,
            event_type,
            exchange.id,
            {
                "exchange_id": exchange.id,
                "staff_id": staff_id,
                "accepted": accepted,
                "inspection_notes": inspection_notes,
            },
        )

        db.commit()
        db.refresh(exchange)
        return exchange

    except Exception:
        db.rollback()
        raise


# ============================================================
# COMPLETE EXCHANGE
# ============================================================

def complete_exchange(
    db: Session,
    exchange_id: int,
    staff_id: str,
    confirmed: bool,
) -> Exchange:

    if not confirmed:
        raise ValueError("Staff confirmation is required")

    if not staff_id:
        raise ValueError("Staff ID is required")

    try:
        exchange = db.execute(
            select(Exchange)
            .where(Exchange.id == exchange_id)
            .options(selectinload(Exchange.lines))
            .with_for_update()
        ).scalar_one_or_none()

        require_record(exchange, "Exchange not found")

        if exchange.status != EXCHANGE_ACCEPTED:
            raise ValueError(
                "Exchange must pass inspection before completion"
            )

        for line in exchange.lines:
            consumed = _consume_reserved_inventory(
                db,
                exchange.replacement_store_id,
                line.replacement_variant_id,
                line.quantity,
            )

            if not consumed:
                raise RuntimeError(
                    "Replacement stock reservation is inconsistent"
                )

        exchange.status = EXCHANGE_COMPLETED
        exchange.completed_by = staff_id
        exchange.completed_at = utc_now()

        add_outbox_event(
            db,
            "exchange.completed",
            exchange.id,
            {
                "exchange_id": exchange.id,
                "staff_id": staff_id,
                "completed_at": exchange.completed_at.isoformat(),
            },
        )

        db.commit()
        db.refresh(exchange)
        return exchange

    except Exception:
        db.rollback()
        raise


# ============================================================
# CURBSIDE ARRIVAL
# ============================================================

def arrive(
    db: Session,
    order_code: str,
    customer_reference: str,
    parking_bay: str,
    vehicle_details: dict | None = None,
) -> Pickup:

    if not customer_reference:
        raise ValueError("Customer reference is required")

    if not parking_bay or not parking_bay.strip():
        raise ValueError("Parking bay is required")

    try:
        order = get_order(db, order_code)

        if order.customer_phone != customer_reference:
            raise ValueError("Order does not belong to this customer")

        if order.status != ORDER_READY:
            raise ValueError("Order is not ready for pickup")

        existing = db.execute(
            select(Pickup)
            .where(Pickup.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        if existing:
            if existing.customer_confirmed:
                raise ValueError("Customer has already confirmed receipt")

            raise ValueError(
                "Pickup arrival is already registered. "
                "Continue the staff verification process."
            )

        linked_hold = db.execute(
            select(StockHold)
            .where(StockHold.hold_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        if linked_hold is not None:
            if linked_hold.status == CANCELLED_HOLD:
                raise ValueError("The stock reservation was cancelled")

            if linked_hold.status == EXPIRED_HOLD:
                reserved = _reserve_inventory(
                    db,
                    linked_hold.store_id,
                    linked_hold.variant_id,
                    linked_hold.quantity,
                )

                if not reserved:
                    raise ValueError(
                        "The previous reservation expired and "
                        "there is no longer enough stock available. "
                        "Please contact store staff."
                    )

                linked_hold.status = ACTIVE_HOLD

            if linked_hold.status != ACTIVE_HOLD:
                raise ValueError("Invalid stock reservation status")

            linked_hold.expires_at = (
                utc_now() + timedelta(minutes=PICKUP_HOLD_MINUTES)
            )

        pickup = Pickup(
            order_code=order_code,
            status=PICKUP_ARRIVED,
            parking_bay=parking_bay.strip(),
            vehicle=json.dumps(vehicle_details or {}, default=str),
            arrived_at=utc_now(),
            verification_passed=False,
            scanned_items_json="[]",
            customer_confirmed=False,
        )

        db.add(pickup)
        db.flush()

        add_outbox_event(
            db,
            "pickup.customer_arrived",
            pickup.id,
            {
                "pickup_id": pickup.id,
                "order_code": order_code,
                "parking_bay": parking_bay.strip(),
            },
        )

        db.commit()
        db.refresh(pickup)
        return pickup

    except Exception:
        db.rollback()
        raise


# ============================================================
# CURBSIDE BARCODE SCANNING
# ============================================================

def verify_pickup_scan(
    db: Session,
    order_code: str,
    scanned_barcodes: list[str],
    staff_id: str,
) -> dict:

    if not staff_id:
        raise ValueError("Staff identity is required")

    if not scanned_barcodes:
        raise ValueError("At least one barcode must be scanned")

    cleaned_barcodes = [
        barcode.strip()
        for barcode in scanned_barcodes
        if isinstance(barcode, str) and barcode.strip()
    ]

    if not cleaned_barcodes:
        raise ValueError("No valid barcodes were supplied")

    try:
        order = get_order(db, order_code)

        pickup = db.execute(
            select(Pickup)
            .where(Pickup.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(pickup, "Pickup arrival not found")

        if pickup.status not in {
            PICKUP_ARRIVED,
            PICKUP_SCANNING,
        }:
            raise ValueError("Pickup is not ready for scanning")

        if pickup.customer_confirmed:
            raise ValueError(
                "Scanning cannot be changed after customer confirmation"
            )

        expected: dict[int, int] = {}

        for line in order.lines:
            expected[line.variant_id] = (
                expected.get(line.variant_id, 0) + line.quantity
            )

        variants = db.execute(
            select(ProductVariant).where(
                ProductVariant.barcode.in_(cleaned_barcodes)
            )
        ).scalars().all()

        barcode_to_variant = {
            variant.barcode: variant.id
            for variant in variants
        }

        scanned: dict[int, int] = {}
        unknown_barcodes: list[str] = []

        for barcode in cleaned_barcodes:
            variant_id = barcode_to_variant.get(barcode)

            if variant_id is None:
                unknown_barcodes.append(barcode)
                continue

            scanned[variant_id] = (
                scanned.get(variant_id, 0) + 1
            )

        missing_items = []

        for variant_id, expected_quantity in expected.items():
            scanned_quantity = scanned.get(variant_id, 0)

            if scanned_quantity < expected_quantity:
                missing_items.append(
                    {
                        "variant_id": variant_id,
                        "quantity_missing": (
                            expected_quantity - scanned_quantity
                        ),
                    }
                )

        unexpected_items = []

        for variant_id, scanned_quantity in scanned.items():
            expected_quantity = expected.get(variant_id, 0)

            if scanned_quantity > expected_quantity:
                unexpected_items.append(
                    {
                        "variant_id": variant_id,
                        "quantity_unexpected": (
                            scanned_quantity - expected_quantity
                        ),
                    }
                )

        verified = (
            not missing_items
            and not unexpected_items
            and not unknown_barcodes
        )

        pickup.verification_passed = verified

        pickup.scanned_items_json = json.dumps(
            {
                "barcodes": cleaned_barcodes,
                "scanned_quantities": scanned,
                "unknown_barcodes": unknown_barcodes,
                "missing_items": missing_items,
                "unexpected_items": unexpected_items,
            }
        )

        pickup.status = (
            PICKUP_READY if verified else PICKUP_SCANNING
        )

        add_outbox_event(
            db,
            "pickup.items_scanned",
            pickup.id,
            {
                "pickup_id": pickup.id,
                "order_code": order_code,
                "staff_id": staff_id,
                "verified": verified,
                "missing_items": missing_items,
                "unexpected_items": unexpected_items,
                "unknown_barcodes": unknown_barcodes,
            },
        )

        db.commit()

        return {
            "verified": verified,
            "expected_items": expected,
            "scanned_items": scanned,
            "missing_items": missing_items,
            "unexpected_items": unexpected_items,
            "unknown_barcodes": unknown_barcodes,
            "message": (
                "All items verified. Staff may proceed with physical handoff."
                if verified
                else (
                    "Item mismatch. Handoff blocked. "
                    "Rescan or resolve the mismatch."
                )
            ),
        }

    except Exception:
        db.rollback()
        raise


# ============================================================
# CUSTOMER RECEIPT CONFIRMATION
# ============================================================

def confirm_customer_pickup(
    db: Session,
    order_code: str,
    customer_reference: str,
) -> Pickup:

    if not customer_reference:
        raise ValueError("Customer identity is required")

    try:
        order = db.execute(
            select(RetailOrder)
            .where(RetailOrder.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(order, "Order not found")

        if order.customer_phone != customer_reference:
            raise ValueError("This order does not belong to your account")

        pickup = db.execute(
            select(Pickup)
            .where(Pickup.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(pickup, "Pickup arrival not found")

        if pickup.status != PICKUP_READY:
            raise ValueError(
                "All items must pass barcode verification first"
            )

        if not pickup.verification_passed:
            raise ValueError("Barcode verification has not passed")

        if pickup.customer_confirmed:
            raise ValueError(
                "Customer confirmation has already been recorded"
            )

        pickup.customer_confirmed = True

        add_outbox_event(
            db,
            "pickup.customer_confirmed",
            pickup.id,
            {
                "pickup_id": pickup.id,
                "order_code": order_code,
            },
        )

        db.commit()
        db.refresh(pickup)
        return pickup

    except Exception:
        db.rollback()
        raise


# ============================================================
# CURBSIDE PHYSICAL HANDOFF
# ============================================================

def complete_handoff(
    db: Session,
    order_code: str,
    staff_id: str,
    staff_confirmed_physical_handoff: bool,
) -> Pickup:

    if not staff_id:
        raise ValueError("Staff identity is required")

    if not staff_confirmed_physical_handoff:
        raise ValueError(
            "Staff must confirm that the physical handoff occurred"
        )

    try:
        order = db.execute(
            select(RetailOrder)
            .where(RetailOrder.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(order, "Order not found")

        pickup = db.execute(
            select(Pickup)
            .where(Pickup.order_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        require_record(pickup, "Pickup not found")

        if pickup.status != PICKUP_READY:
            raise ValueError(
                "All items must be verified before handoff"
            )

        if not pickup.verification_passed:
            raise ValueError(
                "Pickup barcode verification has not passed"
            )

        if not pickup.customer_confirmed:
            raise ValueError(
                "Customer receipt confirmation is required"
            )

        if order.status != ORDER_READY:
            raise ValueError("Order is not ready for handoff")

        hold = db.execute(
            select(StockHold)
            .where(StockHold.hold_code == order_code)
            .with_for_update()
        ).scalar_one_or_none()

        if hold is not None:
            if hold.status == CANCELLED_HOLD:
                raise ValueError("The stock reservation was cancelled")

            if hold.status == EXPIRED_HOLD:
                reserved = _reserve_inventory(
                    db,
                    hold.store_id,
                    hold.variant_id,
                    hold.quantity,
                )

                if not reserved:
                    raise ValueError(
                        "Stock is no longer available. "
                        "Physical handoff cannot be completed."
                    )

                hold.status = ACTIVE_HOLD

            if hold.status != ACTIVE_HOLD:
                raise ValueError("Invalid stock reservation status")

            consumed = _consume_reserved_inventory(
                db,
                hold.store_id,
                hold.variant_id,
                hold.quantity,
            )

            if not consumed:
                raise RuntimeError(
                    "Reserved stock could not be consumed"
                )

            hold.status = "converted"

        pickup.status = PICKUP_COMPLETED
        pickup.completed_at = utc_now()
        pickup.staff_handoff_by = staff_id

        order.status = ORDER_COMPLETED

        add_outbox_event(
            db,
            "pickup.completed",
            pickup.id,
            {
                "pickup_id": pickup.id,
                "order_code": order_code,
                "staff_id": staff_id,
                "completed_at": pickup.completed_at.isoformat(),
            },
        )

        db.commit()
        db.refresh(pickup)
        return pickup

    except Exception:
        db.rollback()
        raise


# ============================================================
# ACTIVE CURBSIDE PICKUPS
# ============================================================

def get_active_pickups(db: Session) -> list[Pickup]:
    return db.execute(
        select(Pickup)
        .where(
            Pickup.status.in_(
                [
                    PICKUP_ARRIVED,
                    PICKUP_SCANNING,
                    PICKUP_READY,
                ]
            )
        )
        .order_by(Pickup.arrived_at.asc())
    ).scalars().all()
