import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove, User as TelegramUser

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import MenuCallback
from bot.entrypoints.telegram.states.contact_states import ContactStates

router = Router(name="contact")

logger = logging.getLogger(__name__)


async def notify_admins_of_message(bot: Bot, admin_ids: list[int], from_user: TelegramUser, text: str) -> None:
    """Shared by contact.py's own flow and fallback.py's "send this to the
    curator?" prompt — both end up relaying a user's text the same way."""
    notification = texts.admin_contact_notification(
        from_full_name=from_user.full_name,
        from_username=from_user.username,
        telegram_id=from_user.id,
        text=text,
    )
    keyboard = keyboards.contact_reply_keyboard(from_user.id, admin_ids)
    for admin_id in admin_ids:
        try:
            await bot.send_message(admin_id, notification, reply_markup=keyboard, parse_mode="HTML")
        except TelegramAPIError:
            logger.warning("Failed to deliver contact message to admin %s", admin_id)


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """"Write to us": collects one text message from the user and relays it
    to every admin, who can reply from inside the bot (see admin.py) or
    message the user directly if their @username is visible.

    Uses the one other reply keyboard in the bot (besides request_contact)
    purely to set `input_field_placeholder` — inline keyboards can't carry
    one, and Telegram only exposes it through a reply keyboard.
    """

    async def _exit_to_main_menu(message: Message, ack_text: str) -> None:
        await message.answer(ack_text, reply_markup=ReplyKeyboardRemove(), parse_mode="HTML")
        # Beat before the main menu lands, so the ack line actually gets read
        # instead of being instantly buried — short enough not to read as a hang.
        await asyncio.sleep(0.2)
        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(message.from_user.id)
        await message.answer(
            texts.WELCOME_TEXT, reply_markup=keyboards.main_menu_keyboard(groups, show_history), parse_mode="HTML"
        )

    @router.callback_query(MenuCallback.filter(F.action == "contact"))
    async def start_contact(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(ContactStates.waiting_for_message)
        await callback.message.answer(
            texts.ASK_CONTACT_MESSAGE, reply_markup=keyboards.contact_input_keyboard(), parse_mode="HTML"
        )
        await callback.answer()

    @router.message(ContactStates.waiting_for_message, F.text == texts.BTN_TO_MAIN_MENU)
    async def cancel_contact(message: Message, state: FSMContext) -> None:
        await state.clear()
        await _exit_to_main_menu(message, texts.CONTACT_CANCELLED)

    @router.message(ContactStates.waiting_for_message)
    async def process_contact_message(message: Message, state: FSMContext, bot: Bot) -> None:
        text = (message.text or "").strip()
        if not text:
            await message.answer(texts.INVALID_CONTACT_MESSAGE)
            return

        await state.clear()
        await notify_admins_of_message(bot, admin_ids, message.from_user, text)
        await use_cases.history_service.record_message(message.from_user.id, text)
        await _exit_to_main_menu(message, texts.CONTACT_MESSAGE_SENT)
