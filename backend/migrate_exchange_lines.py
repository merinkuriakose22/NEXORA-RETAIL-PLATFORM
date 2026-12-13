
from sqlalchemy import inspect, text

from backend.database import engine


def add_column_if_missing(
    connection,
    table_name: str,
    column_name: str,
    column_definition: str,
):
    inspector = inspect(connection)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns(table_name)
    }

    if column_name not in existing_columns:
        connection.execute(
            text(
                f"ALTER TABLE {table_name} "
                f"ADD COLUMN {column_name} {column_definition}"
            )
        )


def migrate():
    with engine.begin() as connection:

        # Product barcode
        add_column_if_missing(
            connection,
            "product_variants",
            "barcode",
            "VARCHAR(150)",
        )

        # Stock hold creation timestamp
        add_column_if_missing(
            connection,
            "stock_holds",
            "created_at",
            "DATETIME",
        )

        # Exchange inspection and completion fields
        add_column_if_missing(
            connection,
            "exchanges",
            "inspection_notes",
            "VARCHAR(500)",
        )

        add_column_if_missing(
            connection,
            "exchanges",
            "inspected_by",
            "VARCHAR(100)",
        )

        add_column_if_missing(
            connection,
            "exchanges",
            "completed_by",
            "VARCHAR(100)",
        )

        add_column_if_missing(
            connection,
            "exchanges",
            "completed_at",
            "DATETIME",
        )

        # Pickup timestamps
        add_column_if_missing(
            connection,
            "pickups",
            "arrived_at",
            "DATETIME",
        )

        add_column_if_missing(
            connection,
            "pickups",
            "completed_at",
            "DATETIME",
        )

        # Unique barcode index
        connection.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            ix_product_variants_barcode_unique
            ON product_variants(barcode)
        """))

        # Multi-item exchange table
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS exchange_lines (
                id INTEGER PRIMARY KEY,
                exchange_id INTEGER NOT NULL,
                original_variant_id INTEGER NOT NULL,
                replacement_variant_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,

                FOREIGN KEY(exchange_id)
                    REFERENCES exchanges(id),

                FOREIGN KEY(original_variant_id)
                    REFERENCES product_variants(id),

                FOREIGN KEY(replacement_variant_id)
                    REFERENCES product_variants(id),

                CHECK(quantity > 0)
            )
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS
            ix_exchange_lines_exchange_id
            ON exchange_lines(exchange_id)
        """))

        # Migrate existing single-item exchanges into ExchangeLine.
        connection.execute(text("""
            INSERT INTO exchange_lines (
                exchange_id,
                original_variant_id,
                replacement_variant_id,
                quantity
            )
            SELECT
                e.id,
                e.original_variant_id,
                e.replacement_variant_id,
                e.quantity
            FROM exchanges e
            WHERE NOT EXISTS (
                SELECT 1
                FROM exchange_lines el
                WHERE el.exchange_id = e.id
            )
        """))

        # Backfill existing timestamps.
        connection.execute(text("""
            UPDATE stock_holds
            SET created_at = CURRENT_TIMESTAMP
            WHERE created_at IS NULL
        """))

        connection.execute(text("""
            UPDATE pickups
            SET arrived_at = CURRENT_TIMESTAMP
            WHERE arrived_at IS NULL
        """))

    print("Database migration completed successfully.")


if __name__ == "__main__":
    migrate()
