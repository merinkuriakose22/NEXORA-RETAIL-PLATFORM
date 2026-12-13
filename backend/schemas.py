
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


# ============================================================
# RESERVATION
# ============================================================

class AccountReservationRequest(BaseModel):
    store_id: int = Field(gt=0)
    variant_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=20)
    hold_minutes: int = Field(default=15, ge=1, le=120)


# ============================================================
# PICKUP
# ============================================================

class PickupArrivalRequest(BaseModel):
    order_code: str = Field(min_length=1, max_length=40)
    parking_bay: str = Field(min_length=1, max_length=30)

    vehicle_make: str | None = Field(default=None, max_length=80)
    vehicle_model: str | None = Field(default=None, max_length=80)
    vehicle_colour: str | None = Field(default=None, max_length=50)
    vehicle_registration: str | None = Field(default=None, max_length=20)


class PickupScanItemRequest(BaseModel):
    barcode: str = Field(min_length=1, max_length=150)


class PickupScanRequest(BaseModel):
    items: list[PickupScanItemRequest] = Field(
        min_length=1,
        max_length=30,
    )


class PickupHandoffRequest(BaseModel):
    staff_confirmed_physical_handoff: bool = False


class PickupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_code: str
    status: str
    parking_bay: str
    verification_passed: bool = False
    customer_confirmed: bool = False
    arrived_at: datetime | None = None
    completed_at: datetime | None = None


# ============================================================
# EXCHANGE
# ============================================================

class ExchangeItemRequest(BaseModel):
    original_variant_id: int = Field(gt=0)
    replacement_variant_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=20)


class ExchangeCreateRequest(BaseModel):
    order_code: str = Field(min_length=1, max_length=40)
    replacement_store_id: int = Field(gt=0)

    items: list[ExchangeItemRequest] = Field(
        min_length=1,
        max_length=10,
    )


class ExchangeScanRequest(BaseModel):
    qr_token: str = Field(min_length=1, max_length=500)


class ExchangeInspectionRequest(BaseModel):
    accepted: bool
    inspection_notes: str | None = Field(
        default=None,
        max_length=1000,
    )


class ExchangeCompleteRequest(BaseModel):
    confirmed: bool = False
