"""password manager: password_vaults, password_entries

Revision ID: 0007
Revises: 0006
Create Date: 2026-08-12
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "password_vaults",
        sa.Column("telegram_id", sa.BigInteger, primary_key=True, autoincrement=False),
        sa.Column("master_password_hash", sa.String(255), nullable=False),
        sa.Column("key_salt", sa.LargeBinary, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "password_entries",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("telegram_id", sa.BigInteger, sa.ForeignKey("password_vaults.telegram_id"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("encrypted_password", sa.LargeBinary, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_password_entries_telegram_id", "password_entries", ["telegram_id"])


def downgrade() -> None:
    op.drop_index("ix_password_entries_telegram_id", table_name="password_entries")
    op.drop_table("password_entries")
    op.drop_table("password_vaults")
