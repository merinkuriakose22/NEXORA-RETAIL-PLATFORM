
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import String, Integer, DateTime, Boolean, ForeignKey, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column, Session

from backend.database import Base, engine, get_db
from backend.models import RetailOrder, OrderLine, ProductVariant

router = APIRouter(prefix="/api/prepack", tags=["Pre-Pack Verification"])

EVIDENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "prepack_evidence"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


class PrePackSession(Base):
    __tablename__ = "prepack_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(100))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime)


class PrePackUnit(Base):
    __tablename__ = "prepack_units"
    __table_args__ = (
        UniqueConstraint("order_code", "order_line_id", "unit_index"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(40), nullable=False)
    order_line_id: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_index: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_sku: Mapped[str] = mapped_column(String(80), nullable=False)
    scanned_barcode: Mapped[str] = mapped_column(String(150), nullable=False)
    photo_filename: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


# Create ONLY the two new tables. Existing tables are not altered.
Base.metadata.create_all(
    bind=engine,
    tables=[PrePackSession.__table__, PrePackUnit.__table__],
)


def get_order(db: Session, order_code: str):
    order = db.execute(
        select(RetailOrder).where(RetailOrder.order_code == order_code)
    ).scalar_one_or_none()

    if not order:
        raise HTTPException(404, "Order not found")

    return order


@router.get("/orders/{order_code}")
def get_prepack_order(order_code: str, db: Session = Depends(get_db)):
    order = get_order(db, order_code)

    session = db.execute(
        select(PrePackSession).where(
            PrePackSession.order_code == order_code
        )
    ).scalar_one_or_none()

    units = db.execute(
        select(PrePackUnit).where(
            PrePackUnit.order_code == order_code
        )
    ).scalars().all()

    verified = {
        (u.order_line_id, u.unit_index): u
        for u in units
    }

    items = []
    lines = db.execute(
        select(OrderLine).where(OrderLine.order_id == order.id)
    ).scalars().all()

    total_units = 0
    passed_units = 0

    for line in lines:
        variant = db.get(ProductVariant, line.variant_id)

        if not variant:
            continue

        item_units = []

        for index in range(1, line.quantity + 1):
            total_units += 1
            record = verified.get((line.id, index))

            if record and record.status == "verified" and record.photo_filename:
                passed_units += 1

            item_units.append({
                "unit_index": index,
                "status": record.status if record else "pending",
                "scanned_barcode": record.scanned_barcode if record else None,
                "photo_url": (
                    f"/api/prepack/evidence/{record.photo_filename}"
                    if record else None
                ),
            })

        items.append({
            "order_line_id": line.id,
            "variant_id": variant.id,
            "sku": line.sku,
            "barcode": variant.barcode,
            "size": variant.size,
            "colour": variant.colour,
            "quantity": line.quantity,
            "units": item_units,
        })

    return {
        "order_code": order.order_code,
        "status": order.status,
        "approved": bool(session and session.approved),
        "total_units": total_units,
        "passed_units": passed_units,
        "all_verified": total_units > 0 and passed_units == total_units,
        "items": items,
    }


@router.post("/orders/{order_code}/verify")
async def verify_prepack_unit(
    order_code: str,
    order_line_id: int = Form(...),
    unit_index: int = Form(...),
    scanned_barcode: str = Form(...),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    order = get_order(db, order_code)

    session = db.execute(
        select(PrePackSession).where(
            PrePackSession.order_code == order_code
        )
    ).scalar_one_or_none()

    if session and session.approved:
        raise HTTPException(409, "Packing has already been approved")

    line = db.execute(
        select(OrderLine).where(
            OrderLine.id == order_line_id,
            OrderLine.order_id == order.id,
        )
    ).scalar_one_or_none()

    if not line or unit_index < 1 or unit_index > line.quantity:
        raise HTTPException(400, "Invalid order line or unit number")

    variant = db.get(ProductVariant, line.variant_id)

    if not variant or not variant.barcode:
        raise HTTPException(409, "Expected product barcode is not configured")

    if photo.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(400, "Upload a JPEG, PNG or WEBP photo")

    content = await photo.read()

    if not content or len(content) > 8 * 1024 * 1024:
        raise HTTPException(400, "Photo must be between 1 byte and 8 MB")

    filename = f"{uuid4().hex}.jpg" if photo.content_type == "image/jpeg" else (
        f"{uuid4().hex}.png" if photo.content_type == "image/png"
        else f"{uuid4().hex}.webp"
    )

    (EVIDENCE_DIR / filename).write_bytes(content)

    expected = variant.barcode.strip()
    scanned = scanned_barcode.strip()

    status = "verified" if scanned == expected else "mismatch"

    record = db.execute(
        select(PrePackUnit).where(
            PrePackUnit.order_code == order_code,
            PrePackUnit.order_line_id == order_line_id,
            PrePackUnit.unit_index == unit_index,
        )
    ).scalar_one_or_none()

    if record:
        old_photo = record.photo_filename
        record.expected_sku = line.sku
        record.scanned_barcode = scanned
        record.photo_filename = filename
        record.status = status
        record.verified_at = datetime.now(timezone.utc)

        if old_photo and old_photo != filename:
            old_path = EVIDENCE_DIR / old_photo
            if old_path.exists():
                old_path.unlink()
    else:
        record = PrePackUnit(
            order_code=order_code,
            order_line_id=order_line_id,
            unit_index=unit_index,
            expected_sku=line.sku,
            scanned_barcode=scanned,
            photo_filename=filename,
            status=status,
            verified_at=datetime.now(timezone.utc),
        )
        db.add(record)

    db.commit()

    return {
        "status": status,
        "expected_barcode": expected,
        "scanned_barcode": scanned,
        "photo_url": f"/api/prepack/evidence/{filename}",
        "message": (
            "Item verified successfully"
            if status == "verified"
            else "Barcode mismatch. Do not pack this item."
        ),
    }


@router.get("/evidence/{filename}")
def get_prepack_evidence(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(400, "Invalid filename")

    path = EVIDENCE_DIR / filename

    if not path.is_file():
        raise HTTPException(404, "Evidence photo not found")

    return FileResponse(path)


@router.post("/orders/{order_code}/approve")
def approve_prepack(
    order_code: str,
    staff_name: str = Form(...),
    db: Session = Depends(get_db),
):
    order = get_order(db, order_code)

    session = db.execute(
        select(PrePackSession).where(
            PrePackSession.order_code == order_code
        )
    ).scalar_one_or_none()

    if session and session.approved:
        raise HTTPException(409, "Packing already approved")

    lines = db.execute(
        select(OrderLine).where(OrderLine.order_id == order.id)
    ).scalars().all()

    if not lines:
        raise HTTPException(409, "Order has no items")

    for line in lines:
        for index in range(1, line.quantity + 1):
            record = db.execute(
                select(PrePackUnit).where(
                    PrePackUnit.order_code == order_code,
                    PrePackUnit.order_line_id == line.id,
                    PrePackUnit.unit_index == index,
                )
            ).scalar_one_or_none()

            if not record or record.status != "verified" or not record.photo_filename:
                raise HTTPException(
                    409,
                    f"Unit {index} of order line {line.id} is not verified with photo evidence",
                )

    if not session:
        session = PrePackSession(order_code=order_code)
        db.add(session)

    session.approved = True
    session.approved_by = staff_name.strip()[:100]
    session.approved_at = datetime.now(timezone.utc)

    db.commit()

    return {
        "approved": True,
        "order_code": order_code,
        "approved_by": session.approved_by,
        "message": "All ordered units passed pre-pack verification. Packing approved.",
    }
