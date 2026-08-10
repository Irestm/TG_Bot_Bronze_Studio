"""menu builder: menu_groups, menu_buttons, menu_content_items

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-10
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ACTION_TYPE_VALUES = ("text",)
_CONTENT_TYPE_VALUES = ("text", "photo", "video", "sticker")


def upgrade() -> None:
    op.create_table(
        "menu_groups",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
    )

    op.create_table(
        "menu_buttons",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("group_id", sa.Integer, sa.ForeignKey("menu_groups.id"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("action_type", sa.Enum(*_ACTION_TYPE_VALUES, name="button_action_type", native_enum=False), nullable=False),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
    )
    op.create_index("ix_menu_buttons_group_id", "menu_buttons", ["group_id"])

    op.create_table(
        "menu_content_items",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("button_id", sa.Integer, sa.ForeignKey("menu_buttons.id"), nullable=False),
        sa.Column("content_type", sa.Enum(*_CONTENT_TYPE_VALUES, name="content_item_type", native_enum=False), nullable=False),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
        sa.Column("text", sa.String(4000), nullable=True),
        sa.Column("file_id", sa.String(255), nullable=True),
    )
    op.create_index("ix_menu_content_items_button_id", "menu_content_items", ["button_id"])


def downgrade() -> None:
    op.drop_index("ix_menu_content_items_button_id", table_name="menu_content_items")
    op.drop_table("menu_content_items")
    op.drop_index("ix_menu_buttons_group_id", table_name="menu_buttons")
    op.drop_table("menu_buttons")
    op.drop_table("menu_groups")
