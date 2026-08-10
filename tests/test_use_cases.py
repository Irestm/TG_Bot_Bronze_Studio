from bot.service_layer.unit_of_work import in_memory_uow_factory
from bot.service_layer.use_cases import (
    GetUserCommand,
    GetUserUseCase,
    RegisterUserCommand,
    RegisterUserUseCase,
)


async def test_register_user_creates_new_user() -> None:
    use_case = RegisterUserUseCase(in_memory_uow_factory())

    user = await use_case.execute(RegisterUserCommand(telegram_id=1, full_name="Alice"))

    assert user.telegram_id == 1
    assert user.full_name == "Alice"


async def test_register_user_upserts_same_telegram_id() -> None:
    uow_factory = in_memory_uow_factory()
    register = RegisterUserUseCase(uow_factory)

    first = await register.execute(RegisterUserCommand(telegram_id=1, full_name="Alice"))
    second = await register.execute(RegisterUserCommand(telegram_id=1, full_name="Alice Updated"))

    assert first.telegram_id == second.telegram_id == 1
    assert second.full_name == "Alice Updated"
    assert second.last_seen_at >= first.last_seen_at


async def test_get_user_returns_none_when_missing() -> None:
    get_user = GetUserUseCase(in_memory_uow_factory())

    assert await get_user.execute(GetUserCommand(telegram_id=999)) is None


async def test_get_user_returns_registered_user() -> None:
    uow_factory = in_memory_uow_factory()
    register = RegisterUserUseCase(uow_factory)
    get_user = GetUserUseCase(uow_factory)

    await register.execute(RegisterUserCommand(telegram_id=1, full_name="Alice"))
    found = await get_user.execute(GetUserCommand(telegram_id=1))

    assert found is not None
    assert found.full_name == "Alice"
