"""initial schema: users, orders, tariff_slots

Revision ID: 0001
Revises:
Create Date: 2026-08-10
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TARIFF_VALUES = ("base", "pro", "max", "individual")
_ORDER_STATUS_VALUES = ("new", "waitlist", "pending_manual_payment", "confirmed", "rejected")
_SLOT_TYPE_VALUES = ("max_tariff", "free_consultation")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("telegram_id", sa.BigInteger, primary_key=True, autoincrement=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("telegram_id", sa.BigInteger, nullable=False),
        sa.Column("tariff", sa.Enum(*_TARIFF_VALUES, name="tariff", native_enum=False), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("contact", sa.String(255), nullable=False),
        sa.Column("comment", sa.String(2000), nullable=True),
        sa.Column("status", sa.Enum(*_ORDER_STATUS_VALUES, name="order_status", native_enum=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_orders_telegram_id", "orders", ["telegram_id"])
    op.create_index("ix_orders_status", "orders", ["status"])

    op.create_table(
        "tariff_slots",
        sa.Column("slot_type", sa.Enum(*_SLOT_TYPE_VALUES, name="slot_type", native_enum=False), primary_key=True),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("taken", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("tariff_slots")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_telegram_id", table_name="orders")
    op.drop_table("orders")
    op.drop_table("users")
