from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.adapters.nabve_client import NabveClient
from bot.adapters.orm import start_mappers
from bot.config import Settings
from bot.service_layer.history_service import HistoryService
from bot.service_layer.menu_service import MenuService
from bot.service_layer.order_service import OrderService
from bot.service_layer.password_manager_service import PasswordManagerService
from bot.service_layer.payment_service import PaymentService, PaymentServiceInterface
from bot.service_layer.tariff_service import TariffService
from bot.service_layer.unit_of_work import sqlalchemy_uow_factory
from bot.service_layer.use_cases import (
    FindUserUseCase,
    GetUserUseCase,
    ListBannedUsersUseCase,
    ListNewUsersUseCase,
    ListRecentUsersUseCase,
    ListUsersUseCase,
    RegisterUserUseCase,
    SaveUserPhoneUseCase,
    SetUserBannedUseCase,
)


@dataclass
class UseCases:
    register_user: RegisterUserUseCase
    get_user: GetUserUseCase
    list_users: ListUsersUseCase
    list_recent_users: ListRecentUsersUseCase
    list_new_users: ListNewUsersUseCase
    list_banned_users: ListBannedUsersUseCase
    find_user: FindUserUseCase
    save_user_phone: SaveUserPhoneUseCase
    set_user_banned: SetUserBannedUseCase
    tariff_service: TariffService
    order_service: OrderService
    payment_service: PaymentServiceInterface
    menu_service: MenuService
    history_service: HistoryService
    password_manager_service: PasswordManagerService
    # None when NABVE_BASE_URL/NABVE_API_TOKEN aren't set (see bot/config.py's
    # Settings.nabve_configured) — entrypoints/telegram/nabve.py's router
    # simply isn't registered in that case (see main.py), so nothing ever
    # reads this field as None in practice, but it's Optional rather than a
    # dummy client so a misconfiguration can't silently pretend to work.
    nabve_client: NabveClient | None


def bootstrap(settings: Settings) -> UseCases:
    """Wires concrete adapters to use cases/services.

    This is the single place that knows about concrete implementations
    (SQLAlchemy engine, session factory). Swapping storage again later means
    changing the `uow_factory` line below — nothing in service_layer/ or
    entrypoints/ changes.
    """
    start_mappers()

    engine = create_async_engine(settings.database_url, future=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    uow_factory = sqlalchemy_uow_factory(session_factory)

    return UseCases(
        register_user=RegisterUserUseCase(uow_factory),
        get_user=GetUserUseCase(uow_factory),
        list_users=ListUsersUseCase(uow_factory),
        list_recent_users=ListRecentUsersUseCase(uow_factory),
        list_new_users=ListNewUsersUseCase(uow_factory),
        list_banned_users=ListBannedUsersUseCase(uow_factory),
        find_user=FindUserUseCase(uow_factory),
        save_user_phone=SaveUserPhoneUseCase(uow_factory),
        set_user_banned=SetUserBannedUseCase(uow_factory),
        tariff_service=TariffService(uow_factory),
        order_service=OrderService(uow_factory),
        payment_service=PaymentService(uow_factory),
        menu_service=MenuService(uow_factory),
        history_service=HistoryService(uow_factory),
        password_manager_service=PasswordManagerService(uow_factory),
        nabve_client=NabveClient(settings.nabve_base_url, settings.nabve_api_token)
        if settings.nabve_configured
        else None,
    )
