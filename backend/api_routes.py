
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.database import get_db
from backend.models import (
    Store,
    Product,
    ProductVariant,
    Inventory,
    RetailOrder,
    OrderLine,
    Pickup,
    User,
    StockHold,
)
from backend.schemas import (
    AccountReservationRequest,
    PickupArrivalRequest,
    PickupScanRequest,
    PickupHandoffRequest,
    ExchangeCreateRequest,
    ExchangeScanRequest,
    ExchangeInspectionRequest,
    ExchangeCompleteRequest,
)
from backend.auth_routes import current_user
from backend.services import (
    reserve_stock,
    cancel_stock_hold,
    create_exchange,
    scan_exchange_qr,
    inspect_exchange_item,
    complete_exchange,
    arrive,
    verify_pickup_scan,
    confirm_customer_pickup,
    complete_handoff,
    get_active_pickups,
    search_inventory,
    expire_stock_holds,
)

router = APIRouter(prefix="/api", tags=["Retail Operations"])


# ============================================================
# COMMON HELPERS
# ============================================================

def bad_request(exc: Exception):
    raise HTTPException(
        status_code=400,
        detail=str(exc),
    ) from exc


def require_role(user: User, *roles: str):
    if user.role not in roles:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this operation.",
        )


def customer_reference(user: User) -> str:
    """
    Internal customer reference used by phone-based services.
    """
    return f"+91{user.id:010d}"


def pickup_to_dict(item: Pickup):
    return {
        "id": item.id,
        "order_code": item.order_code,
        "status": item.status,
        "parking_bay": item.parking_bay,
        "verification_passed": item.verification_passed,
        "customer_confirmed": item.customer_confirmed,
        "arrived_at": item.arrived_at,
        "completed_at": item.completed_at,
        "vehicle": item.vehicle,
    }


# ============================================================
# STORES, PRODUCTS AND VARIANTS
# ============================================================

@router.get("/stores")
def list_stores(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Store)
        .where(Store.active.is_(True))
        .order_by(Store.name)
    ).scalars().all()

    return [
        {
            "id": store.id,
            "name": store.name,
            "address": store.address,
            "city": store.city,
            "participates_in_exchanges": store.participates_in_exchanges,
        }
        for store in rows
    ]


@router.get("/products")
def list_products(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Product).order_by(Product.name)
    ).scalars().all()

    return [
        {
            "id": product.id,
            "name": product.name,
            "brand": product.brand,
        }
        for product in rows
    ]


@router.get("/variants")
def list_variants(db: Session = Depends(get_db)):
    rows = db.execute(
        select(ProductVariant).order_by(ProductVariant.id)
    ).scalars().all()

    return [
        {
            "id": variant.id,
            "product_id": variant.product_id,
            "sku": variant.sku,
            "size": variant.size,
            "colour": variant.colour,
            "barcode": variant.barcode,
        }
        for variant in rows
    ]


# ============================================================
# INVENTORY
# ============================================================

@router.get("/inventory")
def inventory_search(
    variant_id: int | None = None,
    city: str | None = None,
    db: Session = Depends(get_db),
):
    expire_stock_holds(db)

    rows = search_inventory(
        db,
        variant_id=variant_id,
        city=city,
    )

    for row in rows:
        inventory = db.execute(
            select(Inventory).where(
                Inventory.store_id == row["store_id"],
                Inventory.variant_id == row["variant_id"],
            )
        ).scalar_one_or_none()

        store = db.get(Store, row["store_id"])
        variant = db.get(ProductVariant, row["variant_id"])

        product = (
            db.get(Product, variant.product_id)
            if variant else None
        )

        row.update({
            "store_address": store.address if store else None,
            "product_name": product.name if product else None,
            "brand": product.brand if product else None,
            "barcode": variant.barcode if variant else None,
            "on_hand": inventory.on_hand if inventory else 0,
            "reserved": inventory.reserved if inventory else 0,
        })

    return {"results": rows}


# ============================================================
# RESERVATIONS
# ============================================================

@router.post("/reservations")
def create_reservation(
    data: AccountReservationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    try:
        expire_stock_holds(db)

        reference = customer_reference(user)

        hold = reserve_stock(
            db,
            data.store_id,
            data.variant_id,
            data.quantity,
            reference,
            data.hold_minutes,
        )

        variant = db.get(ProductVariant, data.variant_id)

        if variant is None:
            raise ValueError("Product variant not found.")

        order = RetailOrder(
            order_code=hold.hold_code,
            customer_phone=reference,
            store_id=data.store_id,
            status="ready_for_pickup",
        )

        db.add(order)
        db.flush()

        db.add(
            OrderLine(
                order_id=order.id,
                variant_id=data.variant_id,
                sku=variant.sku,
                quantity=data.quantity,
            )
        )

        db.commit()
        db.refresh(hold)

        return {
            "id": hold.id,
            "hold_code": hold.hold_code,
            "order_code": order.order_code,
            "store_id": hold.store_id,
            "variant_id": hold.variant_id,
            "quantity": hold.quantity,
            "status": hold.status,
            "created_at": hold.created_at,
            "expires_at": hold.expires_at,
            "customer": user.username,
            "message": "Stock reserved successfully.",
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc


@router.post("/reservations/{hold_id}/cancel")
def cancel_reservation(
    hold_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    reference = customer_reference(user)

    hold = db.get(StockHold, hold_id)

    if hold is None:
        raise HTTPException(
            status_code=404,
            detail="Reservation not found.",
        )

    if hold.phone != reference:
        raise HTTPException(
            status_code=403,
            detail="You cannot cancel another customer's reservation.",
        )

    try:
        result = cancel_stock_hold(
            db,
            hold_id,
            reference,
        )

        order = db.execute(
            select(RetailOrder).where(
                RetailOrder.order_code == result.hold_code
            )
        ).scalar_one_or_none()

        if order and order.status == "ready_for_pickup":
            order.status = "cancelled"

        db.commit()

        return {
            "id": result.id,
            "hold_code": result.hold_code,
            "status": result.status,
            "order_status": order.status if order else None,
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# CUSTOMER ORDERS
# ============================================================

@router.get("/orders/{order_code}")
def order_details(
    order_code: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    reference = customer_reference(user)

    order = db.execute(
        select(RetailOrder)
        .where(
            RetailOrder.order_code == order_code,
            RetailOrder.customer_phone == reference,
        )
        .options(selectinload(RetailOrder.lines))
    ).scalar_one_or_none()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    return {
        "id": order.id,
        "order_code": order.order_code,
        "store_id": order.store_id,
        "status": order.status,
        "items": [
            {
                "variant_id": line.variant_id,
                "sku": line.sku,
                "quantity": line.quantity,
            }
            for line in order.lines
        ],
    }


# ============================================================
# CUSTOMER PICKUP ORDERS
# ============================================================

@router.get("/pickups/mine")
def my_pickup_orders(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """
    Return eligible pickup orders belonging to the authenticated customer.
    """
    require_role(user, "customer")

    reference = customer_reference(user)

    orders = (
        db.execute(
            select(RetailOrder)
            .where(
                RetailOrder.customer_phone == reference,
                RetailOrder.status == "ready_for_pickup",
            )
            .options(
                selectinload(RetailOrder.lines),
                selectinload(RetailOrder.store),
            )
            .order_by(RetailOrder.id.desc())
        )
        .scalars()
        .all()
    )

    results = []

    for order in orders:
        pickup = (
            db.execute(
                select(Pickup)
                .where(Pickup.order_code == order.order_code)
                .order_by(Pickup.id.desc())
            )
            .scalars()
            .first()
        )

        results.append({
            "id": order.id,
            "order_code": order.order_code,
            "order_status": order.status,
            "status": order.status,
            "store_id": order.store_id,
            "store_name": (
                order.store.name if order.store else None
            ),
            "pickup_status": (
                pickup.status if pickup else None
            ),
            "verification_passed": (
                pickup.verification_passed if pickup else False
            ),
            "customer_confirmed": (
                pickup.customer_confirmed if pickup else False
            ),
            "items": [
                {
                    "variant_id": line.variant_id,
                    "sku": line.sku,
                    "quantity": line.quantity,
                }
                for line in order.lines
            ],
        })

    return {
        "results": results,
        "total": len(results),
    }


# ============================================================
# CUSTOMER PICKUP ARRIVAL
# ============================================================

@router.post("/pickups/arrive")
def pickup_arrival(
    data: PickupArrivalRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    reference = customer_reference(user)

    vehicle = {
        "make": data.vehicle_make,
        "model": data.vehicle_model,
        "colour": data.vehicle_colour,
        "registration": data.vehicle_registration,
    }

    try:
        expire_stock_holds(db)

        item = arrive(
            db,
            data.order_code,
            reference,
            data.parking_bay,
            vehicle,
        )

        return pickup_to_dict(item)

    except ValueError as exc:
        db.rollback()
        bad_request(exc)

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc


# ============================================================
# CUSTOMER RECEIPT CONFIRMATION
# ============================================================

@router.post("/pickups/{order_code}/customer-confirm")
def pickup_customer_confirm(
    order_code: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    reference = customer_reference(user)

    try:
        item = confirm_customer_pickup(
            db,
            order_code,
            reference,
        )

        return pickup_to_dict(item)

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# WORKER ACTIVE PICKUPS
# ============================================================

@router.get("/pickups/active")
def active_pickups(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    return [
        pickup_to_dict(pickup)
        for pickup in get_active_pickups(db)
    ]


# ============================================================
# WORKER BARCODE SCANNING
# ============================================================

@router.post("/pickups/{order_code}/scan")
def pickup_scan(
    order_code: str,
    data: PickupScanRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    barcodes = [
        item.barcode
        for item in data.items
    ]

    try:
        item = verify_pickup_scan(
            db,
            order_code,
            barcodes,
            user.username,
        )

        return pickup_to_dict(item)

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# WORKER PHYSICAL HANDOFF
# ============================================================

@router.post("/pickups/{order_code}/complete")
def pickup_complete(
    order_code: str,
    data: PickupHandoffRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    try:
        item = complete_handoff(
            db,
            order_code,
            user.username,
            data.staff_confirmed_physical_handoff,
        )

        return pickup_to_dict(item)

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# CUSTOMER EXCHANGE CREATION
# ============================================================

@router.post("/exchanges")
def exchange_create(
    data: ExchangeCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "customer")

    reference = customer_reference(user)

    try:
        exchange, qr = create_exchange(
            db,
            data.order_code,
            reference,
            data.replacement_store_id,
            [
                item.model_dump()
                for item in data.items
            ],
        )

        return {
            "id": exchange.id,
            "exchange_code": exchange.exchange_code,
            "order_code": data.order_code,
            "replacement_store_id": exchange.replacement_store_id,
            "status": exchange.status,
            "expires_at": exchange.token_expires_at,
            "qr_token": qr,
            "items": [
                item.model_dump()
                for item in data.items
            ],
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc


# ============================================================
# WORKER EXCHANGE QR SCANNING
# ============================================================

@router.post("/exchanges/scan")
def exchange_scan(
    data: ExchangeScanRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    try:
        item = scan_exchange_qr(
            db,
            data.qr_token,
            user.username,
        )

        return {
            "id": item.id,
            "exchange_code": item.exchange_code,
            "status": item.status,
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# WORKER EXCHANGE INSPECTION
# ============================================================

@router.post("/exchanges/{exchange_id}/inspect")
def exchange_inspect(
    exchange_id: int,
    data: ExchangeInspectionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    payload = data.model_dump()
    payload["staff_id"] = user.username

    try:
        item = inspect_exchange_item(
            db,
            exchange_id,
            payload,
        )

        return {
            "id": item.id,
            "exchange_code": item.exchange_code,
            "status": item.status,
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)


# ============================================================
# WORKER EXCHANGE COMPLETION
# ============================================================

@router.post("/exchanges/{exchange_id}/complete")
def exchange_complete(
    exchange_id: int,
    data: ExchangeCompleteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, "worker", "supervisor")

    payload = data.model_dump()
    payload["staff_id"] = user.username

    try:
        item = complete_exchange(
            db,
            exchange_id,
            payload,
        )

        return {
            "id": item.id,
            "exchange_code": item.exchange_code,
            "status": item.status,
        }

    except ValueError as exc:
        db.rollback()
        bad_request(exc)
