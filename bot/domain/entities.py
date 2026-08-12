from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone

from bot.domain.exceptions import SlotsExhausted


@dataclass
class User:
    """A minimal aggregate root to demonstrate the pattern. Replace with your real domain.

    `username` comes from Telegram on every interaction (may be None — not
    every account has one set). `phone` is only ever known if the user shared
    their contact via a request_contact button (e.g. during the order flow);
    Telegram never exposes it otherwise. `last_seen_at` is touched on every
    update by TouchUserMiddleware, independent of `registered_at`.
    """

    telegram_id: int
    full_name: str
    username: str | None = None
    phone: str | None = None
    registered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_banned: bool = False


class Tariff(str, enum.Enum):
    BASE = "base"
    PRO = "pro"
    MAX = "max"
    INDIVIDUAL = "individual"


class OrderStatus(str, enum.Enum):
    NEW = "new"
    WAITLIST = "waitlist"
    PENDING_MANUAL_PAYMENT = "pending_manual_payment"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


@dataclass
class Order:
    """A lead/application for a tariff. `id` is assigned by the repository on `add()`."""

    telegram_id: int
    tariff: Tariff
    name: str
    contact: str
    comment: str | None = None
    status: OrderStatus = OrderStatus.NEW
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class SlotType(str, enum.Enum):
    """Named counters this project needs to limit/track. Add new members here
    instead of creating a near-duplicate aggregate for the next counter."""

    MAX_TARIFF = "max_tariff"
    FREE_CONSULTATION = "free_consultation"


@dataclass
class TariffSlot:
    """A capacity counter (e.g. Max tariff seats, free consultations left).

    Enforces its own invariant (`taken` never exceeds `total`) so callers
    can't push it into an inconsistent state.
    """

    slot_type: SlotType
    total: int
    taken: int = 0

    @property
    def remaining(self) -> int:
        return max(self.total - self.taken, 0)

    @property
    def is_available(self) -> bool:
        return self.remaining > 0

    def take(self) -> None:
        if not self.is_available:
            raise SlotsExhausted(self.slot_type)
        self.taken += 1

    def release(self) -> None:
        self.taken = max(self.taken - 1, 0)


class ButtonActionType(str, enum.Enum):
    """What happens when a user taps an admin-built button.

    Only TEXT exists today (show composed content: text/photo/video/sticker,
    in order). Add new members here as new action types are needed — nothing
    about MenuButton itself has to change.
    """

    TEXT = "text"


@dataclass
class MenuGroup:
    """A top-level entry the admin adds to the main menu; contains buttons."""

    title: str
    position: int = 0
    id: int | None = None


@dataclass
class MenuButton:
    """A button inside a MenuGroup. `action_type` decides what pressing it does."""

    group_id: int
    title: str
    action_type: ButtonActionType = ButtonActionType.TEXT
    position: int = 0
    id: int | None = None


class ContentItemType(str, enum.Enum):
    TEXT = "text"
    PHOTO = "photo"
    VIDEO = "video"
    STICKER = "sticker"


@dataclass
class MenuContentItem:
    """One piece of a button's TEXT-action content, replayed to the user in
    `position` order when they press the button. `text` doubles as the
    caption for PHOTO/VIDEO items."""

    button_id: int
    content_type: ContentItemType
    position: int = 0
    text: str | None = None
    file_id: str | None = None
    id: int | None = None


@dataclass
class ContactMessage:
    """One side of a user<->curator exchange, kept so the user can browse
    the full back-and-forth later. `telegram_id` is always the *user's* id
    regardless of who wrote it — `from_admin` is what tells the two apart."""

    telegram_id: int
    text: str
    from_admin: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    id: int | None = None


@dataclass
class PasswordVault:
    """One per Telegram user — see bot/service_layer/password_manager_service.py
    for how these fields are produced/used. `master_password_hash` is an
    Argon2-encoded string (verification only, via argon2.PasswordHasher) —
    the master password itself is never stored. `key_salt` is a second,
    independently-random salt (not secret — salts never are) used to derive
    the *encryption* key for this user's PasswordEntry rows from the same
    master password via a raw Argon2 KDF call, kept deliberately separate
    from the verification hash's own internal salt so the two derived
    values are cryptographically independent."""

    telegram_id: int
    master_password_hash: str
    key_salt: bytes
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class PasswordEntry:
    """One saved credential. `encrypted_password` is Fernet ciphertext —
    unreadable without the vault's derived key, which is never persisted
    (see PasswordVault and PasswordManagerService)."""

    telegram_id: int
    title: str
    encrypted_password: bytes
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    id: int | None = None
