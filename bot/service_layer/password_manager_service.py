from __future__ import annotations

import base64
import secrets
import string
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from argon2.low_level import Type, hash_secret_raw
from cryptography.fernet import Fernet

from bot.domain.entities import PasswordEntry, PasswordVault
from bot.service_layer.unit_of_work import UnitOfWorkFactory

# Independent from PasswordVault.master_password_hash's own internal salt —
# see that field's docstring for why the encryption key needs its own salt
# rather than reusing Argon2's verification-hash salt.
_KEY_SALT_BYTES = 16
_KEY_LENGTH_BYTES = 32  # Fernet requires a 32-byte key (base64-urlsafe-encoded)
_KDF_TIME_COST = 3
_KDF_MEMORY_COST_KIB = 65536
_KDF_PARALLELISM = 4

_GENERATED_PASSWORD_LENGTH = 20

_password_hasher = PasswordHasher()

_UPPER = string.ascii_uppercase
_LOWER = string.ascii_lowercase
_DIGITS = string.digits
_SYMBOLS = "!@#$%^&*()-_=+"
_ALL_CHARS = _UPPER + _LOWER + _DIGITS + _SYMBOLS


def _derive_key(master_password: str, key_salt: bytes) -> bytes:
    """Raw Argon2id KDF from the master password. Deliberately a different
    salt than the one embedded in master_password_hash (see PasswordVault's
    docstring) — same master password, but the verification hash and this
    encryption key end up cryptographically independent."""
    raw = hash_secret_raw(
        secret=master_password.encode("utf-8"),
        salt=key_salt,
        time_cost=_KDF_TIME_COST,
        memory_cost=_KDF_MEMORY_COST_KIB,
        parallelism=_KDF_PARALLELISM,
        hash_len=_KEY_LENGTH_BYTES,
        type=Type.ID,
    )
    return base64.urlsafe_b64encode(raw)


def _generate_strong_password(length: int = _GENERATED_PASSWORD_LENGTH) -> str:
    """A genuinely random password, via the `secrets` CSPRNG — never derived
    from whatever word the user typed as a trigger when adding an entry.
    See the project README's "Password manager" section for why: a KDF over
    a guessable dictionary word, even salted, has all its real entropy in
    the word itself (salts aren't secret), so it wouldn't actually be
    strong against anyone who knows or guesses the word. True randomness is
    the only way to make "strong" and "different per user for the same
    word" both actually true."""
    categories = (_UPPER, _LOWER, _DIGITS, _SYMBOLS)
    password_chars = [secrets.choice(category) for category in categories]
    password_chars += [secrets.choice(_ALL_CHARS) for _ in range(length - len(password_chars))]
    secrets.SystemRandom().shuffle(password_chars)
    return "".join(password_chars)


class PasswordManagerService:
    """Per-user password vault: an Argon2-verified master password gates a
    Fernet-encrypted set of entries. Neither the master password nor the
    derived encryption key is ever persisted — `create_vault`/`unlock`
    return the key so the caller (see
    bot/entrypoints/telegram/password_manager.py) can hold it in FSM memory
    for the duration of one unlocked session and use it for `add_entry`/
    `reveal`/`update_entry`, then discard it."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def has_vault(self, telegram_id: int) -> bool:
        async with self._uow_factory() as uow:
            return await uow.password_vaults.get(telegram_id) is not None

    async def create_vault(self, telegram_id: int, master_password: str) -> bytes:
        key_salt = secrets.token_bytes(_KEY_SALT_BYTES)
        vault = PasswordVault(
            telegram_id=telegram_id,
            master_password_hash=_password_hasher.hash(master_password),
            key_salt=key_salt,
        )
        async with self._uow_factory() as uow:
            await uow.password_vaults.add(vault)
            await uow.commit()
        return _derive_key(master_password, key_salt)

    async def unlock(self, telegram_id: int, master_password: str) -> bytes | None:
        """None means either no vault exists yet, or the master password was
        wrong — callers shouldn't need to distinguish the two here (see
        has_vault for that check up front, in the entrypoint's own routing)."""
        async with self._uow_factory() as uow:
            vault = await uow.password_vaults.get(telegram_id)
        if vault is None:
            return None
        try:
            _password_hasher.verify(vault.master_password_hash, master_password)
        except VerifyMismatchError:
            return None
        return _derive_key(master_password, vault.key_salt)

    async def add_entry(self, telegram_id: int, key: bytes, title: str) -> tuple[PasswordEntry, str]:
        """Returns the stored entry and the generated password in plaintext
        — the only time it's ever available outside Fernet.decrypt(); the
        caller must show it to the user now, since reveal() is the only way
        to see it again later."""
        generated_password = _generate_strong_password()
        encrypted = Fernet(key).encrypt(generated_password.encode("utf-8"))
        entry = PasswordEntry(telegram_id=telegram_id, title=title, encrypted_password=encrypted)
        async with self._uow_factory() as uow:
            await uow.password_entries.add(entry)
            await uow.commit()
        return entry, generated_password

    async def list_entries(self, telegram_id: int) -> list[PasswordEntry]:
        async with self._uow_factory() as uow:
            return await uow.password_entries.list_by_user(telegram_id)

    async def get_entry(self, telegram_id: int, entry_id: int) -> PasswordEntry | None:
        """None if the entry doesn't exist *or* belongs to a different
        user — same external signal for both, so a guessed/brute-forced
        entry_id from another user's vault can't be distinguished from a
        typo, and reveals nothing either way."""
        async with self._uow_factory() as uow:
            entry = await uow.password_entries.get(entry_id)
        if entry is None or entry.telegram_id != telegram_id:
            return None
        return entry

    def reveal(self, key: bytes, entry: PasswordEntry) -> str:
        return Fernet(key).decrypt(entry.encrypted_password).decode("utf-8")

    async def update_entry(
        self, telegram_id: int, key: bytes, entry_id: int, title: str
    ) -> tuple[PasswordEntry, str] | None:
        """Same shape as add_entry (regenerates the password — this project
        has no "edit title only, keep the same password" mode, matching the
        original spec's "редактировать" as a full replace)."""
        generated_password = _generate_strong_password()
        encrypted = Fernet(key).encrypt(generated_password.encode("utf-8"))
        async with self._uow_factory() as uow:
            entry = await uow.password_entries.get(entry_id)
            if entry is None or entry.telegram_id != telegram_id:
                return None
            entry.title = title
            entry.encrypted_password = encrypted
            entry.updated_at = datetime.now(timezone.utc)
            await uow.commit()
            return entry, generated_password
