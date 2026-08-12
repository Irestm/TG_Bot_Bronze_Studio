"""SQLAlchemy Core tables + imperative mapping onto the domain dataclasses.

Following cosmicpython's approach (https://www.cosmicpython.com/book/chapter_02_repository.html):
domain entities stay plain dataclasses with zero SQLAlchemy imports; this module
is the only place that knows how they map onto rows. Swapping storage later
never touches bot/domain or bot/service_layer.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
)
from sqlalchemy.orm import registry

from bot.domain.entities import (
    ButtonActionType,
    ContactMessage,
    ContentItemType,
    MenuButton,
    MenuContentItem,
    MenuGroup,
    Order,
    OrderStatus,
    PasswordEntry,
    PasswordVault,
    SlotType,
    Tariff,
    TariffSlot,
    User,
)

metadata = MetaData()
mapper_registry = registry()


def _enum_column(enum_cls: type) -> Enum:
    return Enum(enum_cls, values_callable=lambda obj: [member.value for member in obj], native_enum=False)


users = Table(
    "users",
    metadata,
    Column("telegram_id", BigInteger, primary_key=True, autoincrement=False),
    Column("full_name", String(255), nullable=False),
    Column("username", String(255), nullable=True, index=True),
    Column("phone", String(64), nullable=True, index=True),
    Column("registered_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("is_banned", Boolean, nullable=False, default=False),
)

orders = Table(
    "orders",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("telegram_id", BigInteger, nullable=False, index=True),
    Column("tariff", _enum_column(Tariff), nullable=False),
    Column("name", String(255), nullable=False),
    Column("contact", String(255), nullable=False),
    Column("comment", String(2000), nullable=True),
    Column("status", _enum_column(OrderStatus), nullable=False, index=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

tariff_slots = Table(
    "tariff_slots",
    metadata,
    Column("slot_type", _enum_column(SlotType), primary_key=True),
    Column("total", Integer, nullable=False),
    Column("taken", Integer, nullable=False),
)

menu_groups = Table(
    "menu_groups",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(255), nullable=False),
    Column("position", Integer, nullable=False, default=0),
)

menu_buttons = Table(
    "menu_buttons",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("group_id", Integer, ForeignKey("menu_groups.id"), nullable=False, index=True),
    Column("title", String(255), nullable=False),
    Column("action_type", _enum_column(ButtonActionType), nullable=False),
    Column("position", Integer, nullable=False, default=0),
)

menu_content_items = Table(
    "menu_content_items",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("button_id", Integer, ForeignKey("menu_buttons.id"), nullable=False, index=True),
    Column("content_type", _enum_column(ContentItemType), nullable=False),
    Column("position", Integer, nullable=False, default=0),
    Column("text", String(4000), nullable=True),
    Column("file_id", String(255), nullable=True),
)

contact_messages = Table(
    "contact_messages",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("telegram_id", BigInteger, nullable=False, index=True),
    Column("text", String(4000), nullable=False),
    Column("from_admin", Boolean, nullable=False, default=False),
    Column("created_at", DateTime(timezone=True), nullable=False, index=True),
)

password_vaults = Table(
    "password_vaults",
    metadata,
    Column("telegram_id", BigInteger, primary_key=True, autoincrement=False),
    Column("master_password_hash", String(255), nullable=False),
    Column("key_salt", LargeBinary, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

password_entries = Table(
    "password_entries",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("telegram_id", BigInteger, ForeignKey("password_vaults.telegram_id"), nullable=False, index=True),
    Column("title", String(255), nullable=False),
    Column("encrypted_password", LargeBinary, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

_mappers_started = False


def start_mappers() -> None:
    """Idempotent: safe to call multiple times (e.g. across tests importing bootstrap)."""
    global _mappers_started
    if _mappers_started:
        return
    mapper_registry.map_imperatively(User, users)
    mapper_registry.map_imperatively(Order, orders)
    mapper_registry.map_imperatively(TariffSlot, tariff_slots)
    mapper_registry.map_imperatively(MenuGroup, menu_groups)
    mapper_registry.map_imperatively(MenuButton, menu_buttons)
    mapper_registry.map_imperatively(MenuContentItem, menu_content_items)
    mapper_registry.map_imperatively(ContactMessage, contact_messages)
    mapper_registry.map_imperatively(PasswordVault, password_vaults)
    mapper_registry.map_imperatively(PasswordEntry, password_entries)
    _mappers_started = True
