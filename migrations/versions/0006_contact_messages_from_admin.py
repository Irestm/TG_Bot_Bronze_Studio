"""contact_messages: from_admin, so replies show up in history alongside the user's own messages

Revision ID: 0006
Revises: 0005
Create Date: 2026-08-10
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "contact_messages",
        sa.Column("from_admin", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.alter_column("contact_messages", "from_admin", server_default=None)


def downgrade() -> None:
    op.drop_column("contact_messages", "from_admin")
