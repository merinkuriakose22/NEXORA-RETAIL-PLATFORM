
from backend.database import engine, Base, SessionLocal
from backend.models import Store, Product, ProductVariant, Inventory


def seed_database():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Create or reuse store
        store = db.query(Store).filter_by(
            name="Demo Retail Store"
        ).first()

        if not store:
            store = Store(
                name="Demo Retail Store",
                address="Thiruvananthapuram, Kerala, India",
                active=True,
                participates_in_exchanges=True
            )
            db.add(store)
            db.flush()

        # Create or reuse product
        product = db.query(Product).filter_by(
            name="T-Shirt",
            brand="Retail Basics"
        ).first()

        if not product:
            product = Product(
                name="T-Shirt",
                brand="Retail Basics"
            )
            db.add(product)
            db.flush()

        # Sample variants and stock
        sample_variants = [
            ("TS-BLK-M-001", "M", "Black", 12),
            ("TS-BLK-L-001", "L", "Black", 8),
            ("TS-WHT-M-001", "M", "White", 5),
        ]

        for sku, size, colour, quantity in sample_variants:

            variant = db.query(ProductVariant).filter_by(
                sku=sku
            ).first()

            if not variant:
                variant = ProductVariant(
                    product_id=product.id,
                    sku=sku,
                    size=size,
                    colour=colour,
                    barcode=sku,
                )
                db.add(variant)
                db.flush()
            elif not variant.barcode:
                # Use SKU as a usable demo barcode until a real barcode is supplied.
                variant.barcode = sku

            inventory = db.query(Inventory).filter_by(
                store_id=store.id,
                variant_id=variant.id
            ).first()

            if not inventory:
                inventory = Inventory(
                    store_id=store.id,
                    variant_id=variant.id,
                    on_hand=quantity,
                    reserved=0
                )
                db.add(inventory)

        db.commit()
        print("Sample inventory seeded successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
