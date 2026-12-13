import os

import pytest
from sqlalchemy import create_engine, text


DATABASE_URL = os.getenv("DATABASE_URL", "")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg://")),
    reason="PostgreSQL migration assertion runs only in the PostgreSQL CI job.",
)


def test_postgres_payment_method_enum_contains_other():
    engine = create_engine(DATABASE_URL)

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_enum AS enum_value
                        JOIN pg_type AS enum_type
                          ON enum_type.oid = enum_value.enumtypid
                        WHERE enum_type.typname = 'paymentmethod'
                          AND enum_value.enumlabel = 'OTHER'
                    )
                    """
                )
            ).scalar_one()

        assert result is True
    finally:
        engine.dispose()
