import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

from bot.bootstrap import bootstrap
from bot.config import get_settings
from bot.entrypoints.telegram import (
    admin,
    admin_tools,
    contact,
    custom_menu,
    faq,
    fallback,
    handlers,
    history,
    individual,
    menu_builder,
    nabve,
    order,
    password_manager,
    tariffs,
    texts,
    voice,
)
from bot.entrypoints.telegram.middlewares import TouchUserMiddleware
from bot.service_layer.summarization_service import SummarizationService
from bot.service_layer.transcription_service import TranscriptionService

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    settings = get_settings()
    use_cases = bootstrap(settings)
    admin_ids = settings.admin_id_list
    bot = Bot(token=settings.bot_token)

    handlers.register_handlers(handlers.router, use_cases, settings.course_banner_path)
    tariffs.register_handlers(tariffs.router, use_cases)
    individual.register_handlers(individual.router, use_cases)
    faq.register_handlers(faq.router, use_cases)
    contact.register_handlers(contact.router, use_cases, admin_ids)
    history.register_handlers(history.router, use_cases)
    custom_menu.register_handlers(custom_menu.router, use_cases)
    order.register_handlers(order.router, use_cases, admin_ids)
    admin.register_handlers(admin.router, use_cases, admin_ids)
    admin_tools.register_handlers(admin_tools.router, use_cases, admin_ids)
    menu_builder.register_handlers(menu_builder.router, use_cases, admin_ids)
    password_manager.register_handlers(password_manager.router, use_cases)
    # Only registered when NABVE_BASE_URL/NABVE_API_TOKEN are both set (see
    # bot/bootstrap.py — nabve_client is None otherwise) — an unconfigured
    # "🤖 NABVE" button with no handler behind it would be worse than no
    # button at all.
    if use_cases.nabve_client is not None:
        nabve.register_handlers(nabve.router, use_cases, admin_ids)

    logger.info("Loading Whisper model (%s)...", settings.whisper_model_size)
    transcription_service = TranscriptionService(settings.whisper_model_size)
    logger.info("Loading summarization model...")
    summarization_service = SummarizationService()
    bot_user = await bot.get_me()
    voice.register_handlers(voice.router, transcription_service, summarization_service, bot_user.username)

    fallback.register_handlers(fallback.router, use_cases, admin_ids)

    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(TouchUserMiddleware(use_cases.register_user))
    routers = [
        handlers.router,
        tariffs.router,
        individual.router,
        faq.router,
        contact.router,
        history.router,
        custom_menu.router,
        order.router,
        admin.router,
        admin_tools.router,
        menu_builder.router,
        password_manager.router,
    ]
    if use_cases.nabve_client is not None:
        routers.append(nabve.router)
    routers += [
        voice.router,  # after every FSM-state router, so a voice sent mid-flow still hits that flow's own handling
        fallback.router,  # must stay last: catches any plain text no earlier router claimed
    ]
    for router in routers:
        dp.include_router(router)

    # Default (global) scope: what every regular user sees in the "/" menu.
    # /admin is only added per-chat below, for admin_ids — otherwise it'd be
    # listed (and inviting to tap) for everyone, even though the handler
    # itself already rejects non-admins.
    default_commands = [
        BotCommand(command="start", description="Начать / главное меню"),
        BotCommand(command="passwords", description="Менеджер паролей"),
        BotCommand(command="delit", description="Очистить чат с ботом"),
    ]
    await bot.set_my_commands(default_commands, scope=BotCommandScopeDefault())
    for admin_id in admin_ids:
        try:
            await bot.set_my_commands(
                [*default_commands, BotCommand(command="admin", description="Админ-панель")],
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
        except TelegramAPIError:
            logger.warning("Failed to set admin command scope for %s (bot may not have a chat with them yet).", admin_id)
    await bot.set_my_description(texts.BOT_DESCRIPTION)
    await bot.set_my_short_description(texts.BOT_SHORT_DESCRIPTION)

    if not admin_ids:
        logger.warning("ADMIN_IDS is empty — /admin is unreachable and order notifications won't be delivered.")

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bye")
