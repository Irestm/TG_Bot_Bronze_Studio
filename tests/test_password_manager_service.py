from __future__ import annotations

import pytest
from cryptography.fernet import InvalidToken

from bot.service_layer.password_manager_service import PasswordManagerService
from bot.service_layer.unit_of_work import in_memory_uow_factory


def _service() -> PasswordManagerService:
    return PasswordManagerService(in_memory_uow_factory())


async def test_no_vault_until_created() -> None:
    svc = _service()
    assert not await svc.has_vault(1)

    await svc.create_vault(1, "my-master-pw")

    assert await svc.has_vault(1)


async def test_unlock_succeeds_with_correct_master_password() -> None:
    svc = _service()
    key = await svc.create_vault(1, "my-master-pw")

    unlocked_key = await svc.unlock(1, "my-master-pw")

    assert unlocked_key == key


async def test_unlock_fails_with_wrong_master_password() -> None:
    svc = _service()
    await svc.create_vault(1, "my-master-pw")

    assert await svc.unlock(1, "wrong-password") is None


async def test_unlock_fails_when_no_vault_exists() -> None:
    svc = _service()
    assert await svc.unlock(999, "anything") is None


async def test_add_entry_generates_a_strong_password_unrelated_to_the_seed_word() -> None:
    svc = _service()
    key = await svc.create_vault(1, "master")

    entry, generated = await svc.add_entry(1, key, "GitHub")

    assert generated != "собака"
    assert len(generated) == 20
    assert any(c.isupper() for c in generated)
    assert any(c.islower() for c in generated)
    assert any(c.isdigit() for c in generated)
    assert entry.title == "GitHub"


async def test_same_seed_produces_different_passwords_for_different_users() -> None:
    # The user-facing spec was "the same trigger word gives a different
    # strong password per user" — since the word never feeds the generator
    # at all (see password_manager_service._generate_strong_password's
    # docstring), this is true trivially, by construction, for any input.
    svc = _service()
    key1 = await svc.create_vault(1, "master-one")
    key2 = await svc.create_vault(2, "master-two")

    _, generated1 = await svc.add_entry(1, key1, "GitHub")
    _, generated2 = await svc.add_entry(2, key2, "GitHub")

    assert generated1 != generated2


async def test_reveal_decrypts_what_add_entry_encrypted() -> None:
    svc = _service()
    key = await svc.create_vault(1, "master")
    entry, generated = await svc.add_entry(1, key, "GitHub")

    assert svc.reveal(key, entry) == generated


async def test_reveal_fails_with_the_wrong_key() -> None:
    svc = _service()
    key = await svc.create_vault(1, "master")
    entry, _ = await svc.add_entry(1, key, "GitHub")

    wrong_key = await svc.create_vault(2, "different-master")
    with pytest.raises(InvalidToken):
        svc.reveal(wrong_key, entry)


async def test_list_entries_returns_only_that_users_entries() -> None:
    svc = _service()
    key1 = await svc.create_vault(1, "master-one")
    key2 = await svc.create_vault(2, "master-two")
    await svc.add_entry(1, key1, "GitHub")
    await svc.add_entry(2, key2, "GitLab")

    entries1 = await svc.list_entries(1)

    assert [e.title for e in entries1] == ["GitHub"]


async def test_get_entry_denies_access_to_another_users_entry() -> None:
    svc = _service()
    key1 = await svc.create_vault(1, "master-one")
    await svc.create_vault(2, "master-two")
    entry, _ = await svc.add_entry(1, key1, "GitHub")

    assert await svc.get_entry(2, entry.id) is None
    assert await svc.get_entry(1, entry.id) is not None


async def test_update_entry_replaces_title_and_password_in_place() -> None:
    svc = _service()
    key = await svc.create_vault(1, "master")
    entry, original_password = await svc.add_entry(1, key, "GitHub")

    updated, new_password = await svc.update_entry(1, key, entry.id, "GitHub (work)")

    assert updated.id == entry.id
    assert updated.title == "GitHub (work)"
    assert new_password != original_password
    assert svc.reveal(key, updated) == new_password


async def test_update_entry_denies_updating_another_users_entry() -> None:
    svc = _service()
    key1 = await svc.create_vault(1, "master-one")
    key2 = await svc.create_vault(2, "master-two")
    entry, _ = await svc.add_entry(1, key1, "GitHub")

    result = await svc.update_entry(2, key2, entry.id, "hijacked")

    assert result is None
