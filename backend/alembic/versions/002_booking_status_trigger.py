"""Тригер перевірки допустимих переходів статусу бронювання

Revision ID: 002_booking_status_trigger
Revises: 001_initial_schema
Create Date: 2026-12-06 12:00:00
"""
from typing import Sequence, Union

from alembic import op

revision: str = "002_booking_status_trigger"
down_revision: Union[str, Sequence[str], None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION bookings_validate_status_transition()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF NEW.status IS NOT DISTINCT FROM OLD.status THEN
                RETURN NEW;
            END IF;
            IF (OLD.status, NEW.status) IN (
                ('hold', 'confirmed'),
                ('hold', 'expired'),
                ('hold', 'cancelled'),
                ('confirmed', 'cancelled')
            ) THEN
                RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Недопустимий перехід статусу бронювання: % -> %', OLD.status, NEW.status
                USING ERRCODE = 'check_violation';
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_bookings_validate_status
        BEFORE UPDATE OF status ON bookings
        FOR EACH ROW
        EXECUTE FUNCTION bookings_validate_status_transition();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_bookings_validate_status ON bookings;")
    op.execute("DROP FUNCTION IF EXISTS bookings_validate_status_transition();")
