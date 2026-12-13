
from backend.database import SessionLocal
from backend.models import Store, Product, ProductVariant, Inventory


# Demo catalog. These are sample products and quantities.
CATALOG = [
    {
        "name": "T-Shirt",
        "brand": "Retail Basics",
        "prefix": "TS",
        "colours": ["Black", "White"],
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "name": "Jeans",
        "brand": "Denim Co.",
        "prefix": "JN",
        "colours": ["Blue", "Black"],
        "sizes": ["30", "32", "34", "36"],
    },
    {
        "name": "Hoodie",
        "brand": "Urban Wear",
        "prefix": "HD",
        "colours": ["Black", "Grey"],
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "name": "Sneakers",
        "brand": "StreetStep",
        "prefix": "SN",
        "colours": ["White", "Black"],
        "sizes": ["7", "8", "9", "10"],
    },
    {
        "name": "Shirt",
        "brand": "Classic Wear",
        "prefix": "SH",
        "colours": ["White", "Blue"],
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "name": "Jacket",
        "brand": "Urban Wear",
        "prefix": "JK",
        "colours": ["Black", "Navy"],
        "sizes": ["M", "L", "XL"],
    },
]


# Each shop has independent inventory.
STORES = [
    {
        "name": "Demo Retail Store",
        "city": "Thiruvananthapuram",
        "address": "Thiruvananthapuram, Kerala, India",
    },
    {
        "name": "Kochi Retail Store",
        "city": "Kochi",
        "address": "Kochi, Kerala, India",
    },
    {
        "name": "Kozhikode Retail Store",
        "city": "Kozhikode",
        "address": "Kozhikode, Kerala, India",
    },
]


def get_or_create_store(db, store_data):
    store = (
        db.query(Store)
        .filter(Store.name == store_data["name"])
        .first()
    )

    if store:
        return store, False

    store = Store(
        name=store_data["name"],
        city=store_data["city"],
        address=store_data["address"],
        active=True,
        participates_in_exchanges=True,
    )

    db.add(store)
    db.flush()

    return store, True


def get_or_create_product(db, product_data):
    product = (
        db.query(Product)
        .filter(
            Product.name == product_data["name"],
            Product.brand == product_data["brand"],
        )
        .first()
    )

    if product:
        return product, False

    product = Product(
        name=product_data["name"],
        brand=product_data["brand"],
    )

    db.add(product)
    db.flush()

    return product, True


def get_or_create_variant(
    db,
    product,
    product_data,
    colour,
    size,
    product_index,
    colour_index,
    size_index,
):
    variant = (
        db.query(ProductVariant)
        .filter(
            ProductVariant.product_id == product.id,
            ProductVariant.colour == colour,
            ProductVariant.size == size,
        )
        .first()
    )

    if variant:
        # Preserve existing SKU and barcode.
        return variant, False

    colour_code = "".join(
        character for character in colour.upper()
        if character.isalnum()
    )[:3]

    base_sku = (
        f"{product_data['prefix']}-"
        f"{colour_code}-{size}-001"
    )

    sku = base_sku
    suffix = 2

    # Protect the unique SKU constraint.
    while db.query(ProductVariant).filter(
        ProductVariant.sku == sku
    ).first():
        sku = (
            f"{product_data['prefix']}-"
            f"{colour_code}-{size}-{suffix:03d}"
        )
        suffix += 1

    # Generate a 13-digit demo barcode.
    barcode = (
        f"8901"
        f"{product_index:02d}"
        f"{colour_index:02d}"
        f"{size_index:02d}"
        f"001"
    )

    variant = ProductVariant(
        product_id=product.id,
        sku=sku,
        size=size,
        colour=colour,
        barcode=barcode,
    )

    db.add(variant)
    db.flush()

    return variant, True


def get_or_create_inventory(
    db,
    store,
    variant,
    product_index,
    variant_index,
    store_index,
):
    inventory = (
        db.query(Inventory)
        .filter(
            Inventory.store_id == store.id,
            Inventory.variant_id == variant.id,
        )
        .first()
    )

    if inventory:
        # Never overwrite existing stock or reservations.
        return False

    # Deterministic demo quantity, different by shop and variant.
    quantity = 8 + (
        (product_index * 7 + variant_index * 3 + store_index * 5)
        % 18
    )

    inventory = Inventory(
        store_id=store.id,
        variant_id=variant.id,
        on_hand=quantity,
        reserved=0,
    )

    db.add(inventory)
    return True


def seed_catalog():
    db = SessionLocal()

    counts = {
        "stores": 0,
        "products": 0,
        "variants": 0,
        "inventory": 0,
    }

    try:
        # Create or reuse stores.
        stores = []

        for store_data in STORES:
            store, created = get_or_create_store(db, store_data)

            if created:
                counts["stores"] += 1

            stores.append(store)

        db.flush()

        # Create or reuse products and variants.
        for product_index, product_data in enumerate(CATALOG, start=1):
            product, created = get_or_create_product(
                db, product_data
            )

            if created:
                counts["products"] += 1

            for colour_index, colour in enumerate(
                product_data["colours"], start=1
            ):
                for size_index, size in enumerate(
                    product_data["sizes"], start=1
                ):
                    variant, created = get_or_create_variant(
                        db=db,
                        product=product,
                        product_data=product_data,
                        colour=colour,
                        size=size,
                        product_index=product_index,
                        colour_index=colour_index,
                        size_index=size_index,
                    )

                    if created:
                        counts["variants"] += 1

                    # Give every shop its own stock record.
                    for store_index, store in enumerate(stores, start=1):
                        created = get_or_create_inventory(
                            db=db,
                            store=store,
                            variant=variant,
                            product_index=product_index,
                            variant_index=(
                                colour_index * 10 + size_index
                            ),
                            store_index=store_index,
                        )

                        if created:
                            counts["inventory"] += 1

        db.commit()

        print("\nCATALOG SEED COMPLETED")
        print("----------------------")
        print("New stores:", counts["stores"])
        print("New products:", counts["products"])
        print("New variants:", counts["variants"])
        print("New inventory records:", counts["inventory"])

        print("\nStores:")
        for store in stores:
            print(f"- {store.name} ({store.city})")

        print("\nExisting stock and product records were preserved.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_catalog()
