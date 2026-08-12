from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.domain.entities import (
    ContactMessage,
    MenuButton,
    MenuContentItem,
    MenuGroup,
    Order,
    OrderStatus,
    PasswordEntry,
    PasswordVault,
    SlotType,
    TariffSlot,
    User,
)

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------


class AbstractUserRepository(ABC):
    """Collection-like access to users. Swap the implementation, never the interface."""

    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def get(self, telegram_id: int) -> User | None: ...

    @abstractmethod
    async def list_all(self) -> list[User]: ...

    @abstractmethod
    async def list_recent(self, limit: int) -> list[User]:
        """Most recently active users first (by last_seen_at)."""
        ...

    @abstractmethod
    async def list_newest(self, limit: int) -> list[User]:
        """Most recently registered users first (by registered_at)."""
        ...

    @abstractmethod
    async def find_by_username(self, username: str) -> User | None: ...

    @abstractmethod
    async def find_by_phone(self, phone: str) -> User | None: ...

    @abstractmethod
    async def list_banned(self) -> list[User]: ...


class InMemoryUserRepository(AbstractUserRepository):
    """Reference implementation for development/tests. Replace with e.g. a SQLAlchemy
    repository once there's a real database, without touching use cases or handlers."""

    def __init__(self) -> None:
        self._users: dict[int, User] = {}

    async def add(self, user: User) -> None:
        self._users[user.telegram_id] = user

    async def get(self, telegram_id: int) -> User | None:
        return self._users.get(telegram_id)

    async def list_all(self) -> list[User]:
        return list(self._users.values())

    async def list_recent(self, limit: int) -> list[User]:
        users = sorted(self._users.values(), key=lambda user: user.last_seen_at, reverse=True)
        return users[:limit]

    async def list_newest(self, limit: int) -> list[User]:
        users = sorted(self._users.values(), key=lambda user: user.registered_at, reverse=True)
        return users[:limit]

    async def find_by_username(self, username: str) -> User | None:
        username = username.lower()
        for user in self._users.values():
            if user.username and user.username.lower() == username:
                return user
        return None

    async def find_by_phone(self, phone: str) -> User | None:
        for user in self._users.values():
            if user.phone == phone:
                return user
        return None

    async def list_banned(self) -> list[User]:
        return [user for user in self._users.values() if user.is_banned]


class SqlAlchemyUserRepository(AbstractUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user: User) -> None:
        self._session.add(user)
        await self._session.flush()

    async def get(self, telegram_id: int) -> User | None:
        return await self._session.get(User, telegram_id)

    async def list_all(self) -> list[User]:
        result = await self._session.execute(select(User))
        return list(result.scalars().all())

    async def list_recent(self, limit: int) -> list[User]:
        result = await self._session.execute(select(User).order_by(User.last_seen_at.desc()).limit(limit))
        return list(result.scalars().all())

    async def list_newest(self, limit: int) -> list[User]:
        result = await self._session.execute(select(User).order_by(User.registered_at.desc()).limit(limit))
        return list(result.scalars().all())

    async def find_by_username(self, username: str) -> User | None:
        result = await self._session.execute(select(User).where(User.username.ilike(username)))
        return result.scalars().first()

    async def find_by_phone(self, phone: str) -> User | None:
        result = await self._session.execute(select(User).where(User.phone == phone))
        return result.scalars().first()

    async def list_banned(self) -> list[User]:
        result = await self._session.execute(select(User).where(User.is_banned.is_(True)))
        return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


class AbstractOrderRepository(ABC):
    @abstractmethod
    async def add(self, order: Order) -> None: ...

    @abstractmethod
    async def get(self, order_id: int) -> Order | None: ...

    @abstractmethod
    async def list_by_status(self, status: OrderStatus) -> list[Order]: ...

    @abstractmethod
    async def list_all(self) -> list[Order]: ...


class InMemoryOrderRepository(AbstractOrderRepository):
    def __init__(self) -> None:
        self._orders: dict[int, Order] = {}
        self._next_id = 1

    async def add(self, order: Order) -> None:
        order.id = self._next_id
        self._orders[order.id] = order
        self._next_id += 1

    async def get(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    async def list_by_status(self, status: OrderStatus) -> list[Order]:
        return [order for order in self._orders.values() if order.status == status]

    async def list_all(self) -> list[Order]:
        return list(self._orders.values())


class SqlAlchemyOrderRepository(AbstractOrderRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, order: Order) -> None:
        self._session.add(order)
        await self._session.flush()  # populates order.id before commit

    async def get(self, order_id: int) -> Order | None:
        return await self._session.get(Order, order_id)

    async def list_by_status(self, status: OrderStatus) -> list[Order]:
        result = await self._session.execute(select(Order).where(Order.status == status))
        return list(result.scalars().all())

    async def list_all(self) -> list[Order]:
        result = await self._session.execute(select(Order))
        return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Tariff slots (capacity counters: Max seats, free consultations, ...)
# ---------------------------------------------------------------------------


class AbstractTariffSlotRepository(ABC):
    @abstractmethod
    async def add(self, slot: TariffSlot) -> None: ...

    @abstractmethod
    async def get(self, slot_type: SlotType) -> TariffSlot | None: ...


class InMemoryTariffSlotRepository(AbstractTariffSlotRepository):
    def __init__(self) -> None:
        self._slots: dict[SlotType, TariffSlot] = {}

    async def add(self, slot: TariffSlot) -> None:
        self._slots[slot.slot_type] = slot

    async def get(self, slot_type: SlotType) -> TariffSlot | None:
        return self._slots.get(slot_type)


class SqlAlchemyTariffSlotRepository(AbstractTariffSlotRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, slot: TariffSlot) -> None:
        self._session.add(slot)
        await self._session.flush()

    async def get(self, slot_type: SlotType) -> TariffSlot | None:
        return await self._session.get(TariffSlot, slot_type)


# ---------------------------------------------------------------------------
# Menu builder (admin-defined groups/buttons appended to the main menu)
# ---------------------------------------------------------------------------


class AbstractMenuGroupRepository(ABC):
    @abstractmethod
    async def add(self, group: MenuGroup) -> None: ...

    @abstractmethod
    async def get(self, group_id: int) -> MenuGroup | None: ...

    @abstractmethod
    async def list_all(self) -> list[MenuGroup]: ...

    @abstractmethod
    async def delete(self, group_id: int) -> None: ...


class InMemoryMenuGroupRepository(AbstractMenuGroupRepository):
    def __init__(self) -> None:
        self._groups: dict[int, MenuGroup] = {}
        self._next_id = 1

    async def add(self, group: MenuGroup) -> None:
        group.id = self._next_id
        self._groups[group.id] = group
        self._next_id += 1

    async def get(self, group_id: int) -> MenuGroup | None:
        return self._groups.get(group_id)

    async def list_all(self) -> list[MenuGroup]:
        return sorted(self._groups.values(), key=lambda group: group.position)

    async def delete(self, group_id: int) -> None:
        self._groups.pop(group_id, None)


class SqlAlchemyMenuGroupRepository(AbstractMenuGroupRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, group: MenuGroup) -> None:
        self._session.add(group)
        await self._session.flush()

    async def get(self, group_id: int) -> MenuGroup | None:
        return await self._session.get(MenuGroup, group_id)

    async def list_all(self) -> list[MenuGroup]:
        result = await self._session.execute(select(MenuGroup).order_by(MenuGroup.position))
        return list(result.scalars().all())

    async def delete(self, group_id: int) -> None:
        group = await self._session.get(MenuGroup, group_id)
        if group is not None:
            await self._session.delete(group)


class AbstractMenuButtonRepository(ABC):
    @abstractmethod
    async def add(self, button: MenuButton) -> None: ...

    @abstractmethod
    async def get(self, button_id: int) -> MenuButton | None: ...

    @abstractmethod
    async def list_by_group(self, group_id: int) -> list[MenuButton]: ...

    @abstractmethod
    async def delete(self, button_id: int) -> None: ...


class InMemoryMenuButtonRepository(AbstractMenuButtonRepository):
    def __init__(self) -> None:
        self._buttons: dict[int, MenuButton] = {}
        self._next_id = 1

    async def add(self, button: MenuButton) -> None:
        button.id = self._next_id
        self._buttons[button.id] = button
        self._next_id += 1

    async def get(self, button_id: int) -> MenuButton | None:
        return self._buttons.get(button_id)

    async def list_by_group(self, group_id: int) -> list[MenuButton]:
        buttons = [button for button in self._buttons.values() if button.group_id == group_id]
        return sorted(buttons, key=lambda button: button.position)

    async def delete(self, button_id: int) -> None:
        self._buttons.pop(button_id, None)


class SqlAlchemyMenuButtonRepository(AbstractMenuButtonRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, button: MenuButton) -> None:
        self._session.add(button)
        await self._session.flush()

    async def get(self, button_id: int) -> MenuButton | None:
        return await self._session.get(MenuButton, button_id)

    async def list_by_group(self, group_id: int) -> list[MenuButton]:
        result = await self._session.execute(
            select(MenuButton).where(MenuButton.group_id == group_id).order_by(MenuButton.position)
        )
        return list(result.scalars().all())

    async def delete(self, button_id: int) -> None:
        button = await self._session.get(MenuButton, button_id)
        if button is not None:
            await self._session.delete(button)


class AbstractMenuContentItemRepository(ABC):
    @abstractmethod
    async def add(self, item: MenuContentItem) -> None: ...

    @abstractmethod
    async def list_by_button(self, button_id: int) -> list[MenuContentItem]: ...

    @abstractmethod
    async def delete_by_button(self, button_id: int) -> None: ...


class InMemoryMenuContentItemRepository(AbstractMenuContentItemRepository):
    def __init__(self) -> None:
        self._items: dict[int, MenuContentItem] = {}
        self._next_id = 1

    async def add(self, item: MenuContentItem) -> None:
        item.id = self._next_id
        self._items[item.id] = item
        self._next_id += 1

    async def list_by_button(self, button_id: int) -> list[MenuContentItem]:
        items = [item for item in self._items.values() if item.button_id == button_id]
        return sorted(items, key=lambda item: item.position)

    async def delete_by_button(self, button_id: int) -> None:
        stale_ids = [item_id for item_id, item in self._items.items() if item.button_id == button_id]
        for item_id in stale_ids:
            del self._items[item_id]


class SqlAlchemyMenuContentItemRepository(AbstractMenuContentItemRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, item: MenuContentItem) -> None:
        self._session.add(item)
        await self._session.flush()

    async def list_by_button(self, button_id: int) -> list[MenuContentItem]:
        result = await self._session.execute(
            select(MenuContentItem).where(MenuContentItem.button_id == button_id).order_by(MenuContentItem.position)
        )
        return list(result.scalars().all())

    async def delete_by_button(self, button_id: int) -> None:
        items = await self.list_by_button(button_id)
        for item in items:
            await self._session.delete(item)


# ---------------------------------------------------------------------------
# Contact messages (message history for "write to us")
# ---------------------------------------------------------------------------


class AbstractContactMessageRepository(ABC):
    @abstractmethod
    async def add(self, message: ContactMessage) -> None: ...

    @abstractmethod
    async def has_any(self, telegram_id: int) -> bool: ...

    @abstractmethod
    async def list_between(self, telegram_id: int, start: datetime, end: datetime) -> list[ContactMessage]:
        """Messages in [start, end), oldest first."""
        ...

    @abstractmethod
    async def find_latest_before(self, telegram_id: int, before: datetime) -> ContactMessage | None: ...


class InMemoryContactMessageRepository(AbstractContactMessageRepository):
    def __init__(self) -> None:
        self._messages: dict[int, ContactMessage] = {}
        self._next_id = 1

    async def add(self, message: ContactMessage) -> None:
        message.id = self._next_id
        self._messages[message.id] = message
        self._next_id += 1

    async def has_any(self, telegram_id: int) -> bool:
        return any(m.telegram_id == telegram_id for m in self._messages.values())

    async def list_between(self, telegram_id: int, start: datetime, end: datetime) -> list[ContactMessage]:
        messages = [
            m for m in self._messages.values() if m.telegram_id == telegram_id and start <= m.created_at < end
        ]
        return sorted(messages, key=lambda m: m.created_at)

    async def find_latest_before(self, telegram_id: int, before: datetime) -> ContactMessage | None:
        candidates = [m for m in self._messages.values() if m.telegram_id == telegram_id and m.created_at < before]
        if not candidates:
            return None
        return max(candidates, key=lambda m: m.created_at)


class SqlAlchemyContactMessageRepository(AbstractContactMessageRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, message: ContactMessage) -> None:
        self._session.add(message)
        await self._session.flush()

    async def has_any(self, telegram_id: int) -> bool:
        result = await self._session.execute(
            select(ContactMessage.id).where(ContactMessage.telegram_id == telegram_id).limit(1)
        )
        return result.first() is not None

    async def list_between(self, telegram_id: int, start: datetime, end: datetime) -> list[ContactMessage]:
        result = await self._session.execute(
            select(ContactMessage)
            .where(
                ContactMessage.telegram_id == telegram_id,
                ContactMessage.created_at >= start,
                ContactMessage.created_at < end,
            )
            .order_by(ContactMessage.created_at)
        )
        return list(result.scalars().all())

    async def find_latest_before(self, telegram_id: int, before: datetime) -> ContactMessage | None:
        result = await self._session.execute(
            select(ContactMessage)
            .where(ContactMessage.telegram_id == telegram_id, ContactMessage.created_at < before)
            .order_by(ContactMessage.created_at.desc())
            .limit(1)
        )
        return result.scalars().first()


# ---------------------------------------------------------------------------
# Password manager (per-user vault + entries) — see
# bot/service_layer/password_manager_service.py
# ---------------------------------------------------------------------------


class AbstractPasswordVaultRepository(ABC):
    @abstractmethod
    async def add(self, vault: PasswordVault) -> None: ...

    @abstractmethod
    async def get(self, telegram_id: int) -> PasswordVault | None: ...


class InMemoryPasswordVaultRepository(AbstractPasswordVaultRepository):
    def __init__(self) -> None:
        self._vaults: dict[int, PasswordVault] = {}

    async def add(self, vault: PasswordVault) -> None:
        self._vaults[vault.telegram_id] = vault

    async def get(self, telegram_id: int) -> PasswordVault | None:
        return self._vaults.get(telegram_id)


class SqlAlchemyPasswordVaultRepository(AbstractPasswordVaultRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, vault: PasswordVault) -> None:
        self._session.add(vault)
        await self._session.flush()

    async def get(self, telegram_id: int) -> PasswordVault | None:
        return await self._session.get(PasswordVault, telegram_id)


class AbstractPasswordEntryRepository(ABC):
    @abstractmethod
    async def add(self, entry: PasswordEntry) -> None: ...

    @abstractmethod
    async def get(self, entry_id: int) -> PasswordEntry | None: ...

    @abstractmethod
    async def list_by_user(self, telegram_id: int) -> list[PasswordEntry]:
        """Oldest first — see InMemory/SqlAlchemy implementations."""
        ...


class InMemoryPasswordEntryRepository(AbstractPasswordEntryRepository):
    def __init__(self) -> None:
        self._entries: dict[int, PasswordEntry] = {}
        self._next_id = 1

    async def add(self, entry: PasswordEntry) -> None:
        entry.id = self._next_id
        self._entries[entry.id] = entry
        self._next_id += 1

    async def get(self, entry_id: int) -> PasswordEntry | None:
        return self._entries.get(entry_id)

    async def list_by_user(self, telegram_id: int) -> list[PasswordEntry]:
        entries = [e for e in self._entries.values() if e.telegram_id == telegram_id]
        return sorted(entries, key=lambda e: e.created_at)


class SqlAlchemyPasswordEntryRepository(AbstractPasswordEntryRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entry: PasswordEntry) -> None:
        self._session.add(entry)
        await self._session.flush()

    async def get(self, entry_id: int) -> PasswordEntry | None:
        return await self._session.get(PasswordEntry, entry_id)

    async def list_by_user(self, telegram_id: int) -> list[PasswordEntry]:
        result = await self._session.execute(
            select(PasswordEntry)
            .where(PasswordEntry.telegram_id == telegram_id)
            .order_by(PasswordEntry.created_at)
        )
        return list(result.scalars().all())