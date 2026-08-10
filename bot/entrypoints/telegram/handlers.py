from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, FSInputFile, Message
from aiogram.fsm.context import FSMContext

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import MenuCallback
from bot.entrypoints.telegram.render import render

router = Router(name="core")

# How far back /delit reaches — there's no "since when" anchor tracked
# anymore (see handlers.cmd_start), so a manual clear just sweeps this many
# message ids behind the command itself, best-effort.
_CLEAR_LOOKBACK = 300


def register_handlers(router: Router, use_cases: UseCases, course_banner_path: str = "") -> None:
    """Wires Telegram updates to use cases. Keep this layer thin: no business
    logic here, just translating Telegram I/O to/from use case calls.

    Registration/last-seen tracking happens in TouchUserMiddleware on every
    update, not here — cmd_start no longer calls register_user itself.
    """

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()

        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(message.from_user.id)
        keyboard = keyboards.main_menu_keyboard(groups, show_history)

        banner = Path(course_banner_path) if course_banner_path else None
        if banner and banner.is_file():
            await message.answer_photo(
                FSInputFile(banner), caption=texts.WELCOME_TEXT, reply_markup=keyboard, parse_mode="HTML"
            )
        else:
            await message.answer(texts.WELCOME_TEXT, reply_markup=keyboard, parse_mode="HTML")

    @router.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        await message.answer(texts.HELP_TEXT, parse_mode="HTML")

    @router.message(Command("delit"))
    async def cmd_delit(message: Message, state: FSMContext, bot: Bot) -> None:
        await state.clear()
        chat_id = message.chat.id
        oldest_id = max(message.message_id - _CLEAR_LOOKBACK, 0)
        ids = list(range(message.message_id, oldest_id, -1))
        for i in range(0, len(ids), 100):
            try:
                await bot.delete_messages(chat_id, ids[i : i + 100])
            except TelegramAPIError:
                pass

        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(message.from_user.id)
        await bot.send_message(
            chat_id, texts.WELCOME_TEXT, reply_markup=keyboards.main_menu_keyboard(groups, show_history), parse_mode="HTML"
        )

    @router.callback_query(MenuCallback.filter(F.action == "main"))
    async def show_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(callback.from_user.id)
        await render(callback, texts.WELCOME_TEXT, keyboards.main_menu_keyboard(groups, show_history))
        await callback.answer()

    @router.callback_query(MenuCallback.filter(F.action == "about"))
    async def show_about(callback: CallbackQuery) -> None:
        await render(callback, texts.ABOUT_TEXT, keyboards.back_to_main_keyboard())
        await callback.answer()
