from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Store(Base):
    __tablename__ = "stores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    participates_in_exchanges: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    city: Mapped[str | None] = mapped_column(String(100))
    inventory = relationship("Inventory", back_populates="store")
    orders = relationship("RetailOrder", back_populates="store")
    stock_holds = relationship("StockHold", back_populates="store")


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    variants = relationship("ProductVariant", back_populates="product")


class ProductVariant(Base):
    __tablename__ = "product_variants"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    size: Mapped[str] = mapped_column(String(30), nullable=False)
    colour: Mapped[str] = mapped_column(String(50), nullable=False)
    barcode: Mapped[str | None] = mapped_column(String(150))
    product = relationship("Product", back_populates="variants")
    inventory = relationship("Inventory", back_populates="variant")
    order_lines = relationship("OrderLine", back_populates="variant")
    stock_holds = relationship("StockHold", back_populates="variant")
    original_exchange_lines = relationship("ExchangeLine", foreign_keys="ExchangeLine.original_variant_id", back_populates="original_variant")
    replacement_exchange_lines = relationship("ExchangeLine", foreign_keys="ExchangeLine.replacement_variant_id", back_populates="replacement_variant")


class Inventory(Base):
    __tablename__ = "inventory"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    on_hand: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reserved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    store = relationship("Store", back_populates="inventory")
    variant = relationship("ProductVariant", back_populates="inventory")
    @property
    def quantity_available(self) -> int:
        return max(0, self.on_hand - self.reserved)


class RetailOrder(Base):
    __tablename__ = "retail_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    customer_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ready_for_pickup")
    store = relationship("Store", back_populates="orders")
    lines = relationship("OrderLine", back_populates="order")
    pickups = relationship("Pickup", back_populates="order", primaryjoin="RetailOrder.order_code == foreign(Pickup.order_code)", viewonly=True)
    # Exchange records intentionally reference the original order by its durable order_code.


class OrderLine(Base):
    __tablename__ = "order_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("retail_orders.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    order = relationship("RetailOrder", back_populates="lines")
    variant = relationship("ProductVariant", back_populates="order_lines")


class StockHold(Base):
    __tablename__ = "stock_holds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hold_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    store = relationship("Store", back_populates="stock_holds")
    variant = relationship("ProductVariant", back_populates="stock_holds")


class Exchange(Base):
    __tablename__ = "exchanges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exchange_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    original_order_code: Mapped[str] = mapped_column(String(40), nullable=False)
    original_variant_id: Mapped[int] = mapped_column(Integer, nullable=False)
    replacement_variant_id: Mapped[int] = mapped_column(Integer, nullable=False)
    replacement_store_id: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    token_expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    token_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    inspection_notes: Mapped[str | None] = mapped_column(String(500))
    inspected_by: Mapped[str | None] = mapped_column(String(100))
    completed_by: Mapped[str | None] = mapped_column(String(100))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    lines = relationship("ExchangeLine", back_populates="exchange", cascade="all, delete-orphan")


class ExchangeLine(Base):
    __tablename__ = "exchange_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id"), nullable=False)
    original_variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    replacement_variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    exchange = relationship("Exchange", back_populates="lines")
    original_variant = relationship("ProductVariant", foreign_keys=[original_variant_id], back_populates="original_exchange_lines")
    replacement_variant = relationship("ProductVariant", foreign_keys=[replacement_variant_id], back_populates="replacement_exchange_lines")


class Pickup(Base):
    __tablename__ = "pickups"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(40), nullable=False)
    parking_bay: Mapped[str] = mapped_column(String(30), nullable=False)
    vehicle: Mapped[str] = mapped_column(String(100), nullable=False, default="{}")
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    verification_passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    scanned_items_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    staff_handoff_by: Mapped[str | None] = mapped_column(String(100))
    arrived_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    order = relationship("RetailOrder", back_populates="pickups", primaryjoin="foreign(Pickup.order_code) == RetailOrder.order_code", viewonly=True)


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    contact_email: Mapped[str | None] = mapped_column(String(180))
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    po_number: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    items = relationship("PurchaseOrderItem", back_populates="purchase_order")
    shipments = relationship("SupplierShipment", back_populates="purchase_order")


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    expected_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_order = relationship("PurchaseOrder", back_populates="items")


class SupplierShipment(Base):
    __tablename__ = "supplier_shipments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shipment_reference: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    discrepancies_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime)
    received_at: Mapped[datetime | None] = mapped_column(DateTime)
    purchase_order = relationship("PurchaseOrder", back_populates="shipments")
    items = relationship("ShipmentItem", back_populates="shipment")
    receiving_record = relationship("ReceivingRecord", back_populates="shipment", uselist=False)


class ShipmentItem(Base):
    __tablename__ = "shipment_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("supplier_shipments.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    received_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    damaged_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    shipment = relationship("SupplierShipment", back_populates="items")


class ReceivingRecord(Base):
    __tablename__ = "receiving_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("supplier_shipments.id"), nullable=False, unique=True)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    received_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    shipment = relationship("SupplierShipment", back_populates="receiving_record")

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="customer")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
