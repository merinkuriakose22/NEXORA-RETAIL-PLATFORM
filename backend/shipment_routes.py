
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from backend.database import SessionLocal
from backend.shipment_service import (
    create_supplier,
    create_purchase_order,
    create_shipment,
    verify_shipment,
    receive_shipment,
)

router = APIRouter(prefix="/api", tags=["Shipments"])


class SupplierRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    contact_email: str | None = None


class PurchaseOrderItemRequest(BaseModel):
    sku: str = Field(min_length=1)
    expected_quantity: int = Field(gt=0)


class PurchaseOrderRequest(BaseModel):
    po_number: str = Field(min_length=1, max_length=60)
    supplier_id: int = Field(gt=0)
    store_id: int = Field(gt=0)
    items: list[PurchaseOrderItemRequest] = Field(min_length=1)


class ShipmentItemRequest(BaseModel):
    sku: str = Field(min_length=1)
    received_quantity: int = Field(gt=0)
    damaged_quantity: int = Field(default=0, ge=0)


class ShipmentRequest(BaseModel):
    shipment_reference: str = Field(min_length=1, max_length=100)
    purchase_order_id: int = Field(gt=0)
    items: list[ShipmentItemRequest] = Field(min_length=1)


class ReceiveRequest(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=120)


def run_service(function, *args):
    db = SessionLocal()
    try:
        return function(db, *args)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate or invalid database record."
        ) from exc
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/suppliers")
def add_supplier(data: SupplierRequest):
    return run_service(
        create_supplier,
        data.name,
        data.contact_email,
    )


@router.post("/purchase-orders")
def add_purchase_order(data: PurchaseOrderRequest):
    return run_service(
        create_purchase_order,
        data.po_number,
        data.supplier_id,
        data.store_id,
        [item.model_dump() for item in data.items],
    )


@router.post("/shipments")
def add_shipment(data: ShipmentRequest):
    return run_service(
        create_shipment,
        data.shipment_reference,
        data.purchase_order_id,
        [item.model_dump() for item in data.items],
    )


@router.post("/shipments/{shipment_id}/verify")
def verify(shipment_id: int):
    return run_service(verify_shipment, shipment_id)


@router.post("/shipments/{shipment_id}/receive")
def receive(shipment_id: int, data: ReceiveRequest):
    return run_service(
        receive_shipment,
        shipment_id,
        data.idempotency_key,
    )
