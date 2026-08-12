from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.adapters.repository import (
    AbstractContactMessageRepository,
    AbstractMenuButtonRepository,
    AbstractMenuContentItemRepository,
    AbstractMenuGroupRepository,
    AbstractOrderRepository,
    AbstractPasswordEntryRepository,
    AbstractPasswordVaultRepository,
    AbstractTariffSlotRepository,
    AbstractUserRepository,
    InMemoryContactMessageRepository,
    InMemoryMenuButtonRepository,
    InMemoryMenuContentItemRepository,
    InMemoryMenuGroupRepository,
    InMemoryOrderRepository,
    InMemoryPasswordEntryRepository,
    InMemoryPasswordVaultRepository,
    InMemoryTariffSlotRepository,
    InMemoryUserRepository,
    SqlAlchemyContactMessageRepository,
    SqlAlchemyMenuButtonRepository,
    SqlAlchemyMenuContentItemRepository,
    SqlAlchemyMenuGroupRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyPasswordEntryRepository,
    SqlAlchemyPasswordVaultRepository,
    SqlAlchemyTariffSlotRepository,
    SqlAlchemyUserRepository,
)


class AbstractUnitOfWork(ABC):
    """Groups repositories into a single atomic transaction.

    Use cases/services depend only on this interface, never on a concrete
    repository or database driver — see https://www.cosmicpython.com/book/preface.html.
    """

    users: AbstractUserRepository
    orders: AbstractOrderRepository
    tariff_slots: AbstractTariffSlotRepository
    menu_groups: AbstractMenuGroupRepository
    menu_buttons: AbstractMenuButtonRepository
    menu_content_items: AbstractMenuContentItemRepository
    contact_messages: AbstractContactMessageRepository
    password_vaults: AbstractPasswordVaultRepository
    password_entries: AbstractPasswordEntryRepository

    async def __aenter__(self) -> AbstractUnitOfWork:
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        # Only roll back on an actual exception. Services routinely return
        # entities fetched here for use after the block exits (e.g. rendering
        # them in a Telegram message) — an unconditional rollback would call
        # session.rollback(), which SQLAlchemy defines as expiring every
        # loaded attribute on every object in the session, so those entities
        # would raise DetachedInstanceError the moment anything touches them
        # post-exit. A clean exit (commit already called, or a plain read)
        # just closes the session without that expiry side effect.
        if exc_type is not None:
            await self.rollback()

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...


class InMemoryUnitOfWork(AbstractUnitOfWork):
    """Reference implementation with no real transactional guarantees.

    A real UoW (see SqlAlchemyUnitOfWork below) opens a fresh session per
    instance and calls `session.commit()` / `session.rollback()` here instead.
    """

    def __init__(
        self,
        users: AbstractUserRepository,
        orders: AbstractOrderRepository,
        tariff_slots: AbstractTariffSlotRepository,
        menu_groups: AbstractMenuGroupRepository,
        menu_buttons: AbstractMenuButtonRepository,
        menu_content_items: AbstractMenuContentItemRepository,
        contact_messages: AbstractContactMessageRepository,
        password_vaults: AbstractPasswordVaultRepository,
        password_entries: AbstractPasswordEntryRepository,
    ) -> None:
        self.users = users
        self.orders = orders
        self.tariff_slots = tariff_slots
        self.menu_groups = menu_groups
        self.menu_buttons = menu_buttons
        self.menu_content_items = menu_content_items
        self.contact_messages = contact_messages
        self.password_vaults = password_vaults
        self.password_entries = password_entries
        self.committed = False

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.committed = False


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """Opens one AsyncSession per UoW instance — i.e. per use case call."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> SqlAlchemyUnitOfWork:
        self._session = self._session_factory()
        self.users = SqlAlchemyUserRepository(self._session)
        self.orders = SqlAlchemyOrderRepository(self._session)
        self.tariff_slots = SqlAlchemyTariffSlotRepository(self._session)
        self.menu_groups = SqlAlchemyMenuGroupRepository(self._session)
        self.menu_buttons = SqlAlchemyMenuButtonRepository(self._session)
        self.menu_content_items = SqlAlchemyMenuContentItemRepository(self._session)
        self.contact_messages = SqlAlchemyContactMessageRepository(self._session)
        self.password_vaults = SqlAlchemyPasswordVaultRepository(self._session)
        self.password_entries = SqlAlchemyPasswordEntryRepository(self._session)
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await super().__aexit__(exc_type, exc, tb)
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()


UnitOfWorkFactory = Callable[[], AbstractUnitOfWork]


def in_memory_uow_factory() -> UnitOfWorkFactory:
    """Builds a UoW factory backed by one shared in-memory store.

    A real UoW opens a fresh session per call against a persistent database;
    here the "database" is a set of plain dicts shared by every UoW instance
    the factory produces, so state still survives between calls.
    """
    shared_users = InMemoryUserRepository()
    shared_orders = InMemoryOrderRepository()
    shared_slots = InMemoryTariffSlotRepository()
    shared_menu_groups = InMemoryMenuGroupRepository()
    shared_menu_buttons = InMemoryMenuButtonRepository()
    shared_menu_content_items = InMemoryMenuContentItemRepository()
    shared_contact_messages = InMemoryContactMessageRepository()
    shared_password_vaults = InMemoryPasswordVaultRepository()
    shared_password_entries = InMemoryPasswordEntryRepository()
    return lambda: InMemoryUnitOfWork(
        shared_users,
        shared_orders,
        shared_slots,
        shared_menu_groups,
        shared_menu_buttons,
        shared_menu_content_items,
        shared_contact_messages,
        shared_password_vaults,
        shared_password_entries,
    )


def sqlalchemy_uow_factory(session_factory: async_sessionmaker[AsyncSession]) -> UnitOfWorkFactory:
    return lambda: SqlAlchemyUnitOfWork(session_factory)
