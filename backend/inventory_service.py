
import re

from sqlalchemy.orm import Session
from sqlalchemy import or_

from backend.models import Product, ProductVariant, Inventory, Store


def search_inventory(db: Session, query: str):
    query_lower = query.lower()

    # Identify requested colour
    colours = [
        "black", "white", "blue", "red",
        "green", "yellow", "grey", "gray"
    ]

    requested_colour = next(
        (c for c in colours if c in query_lower),
        None
    )

    # Identify requested size
    size_aliases = {
        "XS": ["xs", "extra small"],
        "S": ["small"],
        "M": ["m", "medium"],
        "L": ["l", "large"],
        "XL": ["xl", "extra large"],
        "XXL": ["xxl", "2xl"]
    }

    requested_size = None

    for size, aliases in size_aliases.items():
        if any(re.search(r"\b" + re.escape(a) + r"\b", query_lower)
               for a in aliases):
            requested_size = size
            break

    # Identify product keywords
    ignored = {
        "find", "search", "show", "available",
        "availability", "stock", "in", "at",
        "the", "a", "an", "for",
        "black", "white", "blue", "red",
        "green", "yellow", "grey", "gray",
        "xs", "s", "m", "l", "xl", "xxl",
        "small", "medium", "large",
        "extra", "2xl"
    }

    words = re.findall(r"[a-z0-9]+", query_lower)
    keywords = [w for w in words if w not in ignored]

    query_filter = or_(
        *[
            Product.name.ilike(f"%{word}%")
            for word in keywords
        ],
        *[
            Product.brand.ilike(f"%{word}%")
            for word in keywords
        ]
    ) if keywords else True

    rows = (
        db.query(Product, ProductVariant, Inventory, Store)
        .join(ProductVariant, Product.id == ProductVariant.product_id)
        .join(Inventory, ProductVariant.id == Inventory.variant_id)
        .join(Store, Inventory.store_id == Store.id)
        .filter(Store.active.is_(True))
        .filter(query_filter)
        .all()
    )

    matches = []

    for product, variant, inventory, store in rows:
        if requested_colour and variant.colour.lower() != requested_colour:
            continue

        if requested_size and variant.size.upper() != requested_size:
            continue

        available = max(0, inventory.on_hand - inventory.reserved)

        if available <= 0:
            continue

        matches.append({
            "product_name": product.name,
            "brand": product.brand,
            "variant_id": variant.id,
            "sku": variant.sku,
            "size": variant.size,
            "colour": variant.colour,
            "store_id": store.id,
            "store_name": store.name,
            "store_address": store.address,
            "on_hand": inventory.on_hand,
            "reserved": inventory.reserved,
            "quantity_available": available
        })

    if not matches:
        return {
            "status": "NOT_FOUND",
            "product_query": query,
            "matches": [],
            "message": "No matching available inventory found."
        }

    return {
        "status": "FOUND",
        "product_query": query,
        "total_matches": len(matches),
        "total_available": sum(
            item["quantity_available"] for item in matches
        ),
        "matches": matches
    }
