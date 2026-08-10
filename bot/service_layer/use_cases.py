from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from bot.domain.entities import User
from bot.service_layer.unit_of_work import UnitOfWorkFactory


def _normalize_phone(value: str) -> str:
    """Digits only, so "+380 96 650 65 04" and "380966506504" match."""
    return "".join(ch for ch in value if ch.isdigit())


@dataclass(frozen=True)
class RegisterUserCommand:
    telegram_id: int
    full_name: str
    username: str | None = None


class RegisterUserUseCase:
    """Upserts a user and touches `last_seen_at`.

    Called on every update (see TouchUserMiddleware), so this is also the
    mechanism behind "who was last in the bot" — not just first-contact
    registration despite the name.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, command: RegisterUserCommand) -> User:
        async with self._uow_factory() as uow:
            user = await uow.users.get(command.telegram_id)
            now = datetime.now(timezone.utc)
            if user is None:
                user = User(
                    telegram_id=command.telegram_id,
                    full_name=command.full_name,
                    username=command.username,
                    last_seen_at=now,
                )
                await uow.users.add(user)
            else:
                user.full_name = command.full_name
                user.username = command.username
                user.last_seen_at = now
            await uow.commit()
            return user


@dataclass(frozen=True)
class GetUserCommand:
    telegram_id: int


class GetUserUseCase:
    """Fetches a previously registered user, or None."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, command: GetUserCommand) -> User | None:
        async with self._uow_factory() as uow:
            return await uow.users.get(command.telegram_id)


class ListUsersUseCase:
    """Fetches every registered user — used e.g. by the admin broadcast flow."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self) -> list[User]:
        async with self._uow_factory() as uow:
            return await uow.users.list_all()


class ListRecentUsersUseCase:
    """Most recently active users first — "who was last in the bot"."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, limit: int = 15) -> list[User]:
        async with self._uow_factory() as uow:
            return await uow.users.list_recent(limit)


class ListNewUsersUseCase:
    """Most recently registered users first."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, limit: int = 15) -> list[User]:
        async with self._uow_factory() as uow:
            return await uow.users.list_newest(limit)


@dataclass(frozen=True)
class FindUserCommand:
    query: str
    """Either "@username" / "username", or a phone number in any formatting."""


class FindUserUseCase:
    """Admin lookup: resolve a Telegram ID from a username or a phone number.

    Phone only ever matches if that user shared their contact at some point
    (see SaveUserPhoneUseCase) — Telegram never exposes it otherwise.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, command: FindUserCommand) -> User | None:
        query = command.query.strip()
        if not query:
            return None

        async with self._uow_factory() as uow:
            username = query[1:] if query.startswith("@") else query
            user = await uow.users.find_by_username(username)
            if user is not None:
                return user

            digits = _normalize_phone(query)
            if digits:
                return await uow.users.find_by_phone(digits)
            return None


@dataclass(frozen=True)
class SaveUserPhoneCommand:
    telegram_id: int
    phone: str


class SaveUserPhoneUseCase:
    """Persists a phone number the user shared via a request_contact button
    onto their User record, so admins can later look them up by it."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, command: SaveUserPhoneCommand) -> None:
        async with self._uow_factory() as uow:
            user = await uow.users.get(command.telegram_id)
            if user is None:
                return
            user.phone = _normalize_phone(command.phone)
            await uow.commit()


@dataclass(frozen=True)
class SetUserBannedCommand:
    telegram_id: int
    banned: bool


class SetUserBannedUseCase:
    """Bans or unbans a user. Enforcement lives in TouchUserMiddleware, which
    checks `User.is_banned` on every update and drops anything from a banned
    user before it reaches a handler."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self, command: SetUserBannedCommand) -> User | None:
        async with self._uow_factory() as uow:
            user = await uow.users.get(command.telegram_id)
            if user is None:
                return None
            user.is_banned = command.banned
            await uow.commit()
            return user


class ListBannedUsersUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def execute(self) -> list[User]:
        async with self._uow_factory() as uow:
            return await uow.users.list_banned()
