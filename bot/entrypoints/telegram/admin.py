import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import (
    AdminBanCallback,
    AdminListCallback,
    AdminMenuCallback,
    AdminOrderCallback,
    AdminSlotsCallback,
    AdminUsersCallback,
    ContactReplyCallback,
)
from bot.entrypoints.telegram.render import render, try_delete
from bot.entrypoints.telegram.states.admin_states import BroadcastStates, FindUserStates, SlotsStates
from bot.entrypoints.telegram.states.contact_states import AdminReplyStates
from bot.service_layer.tariff_service import TARIFFS
from bot.service_layer.use_cases import FindUserCommand, GetUserCommand, SetUserBannedCommand

router = Router(name="admin")

logger = logging.getLogger(__name__)

_ORDERS_PAGE_SIZE = 5


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    router.message.filter(F.from_user.id.in_(admin_ids))
    router.callback_query.filter(F.from_user.id.in_(admin_ids))

    # Whether to show the "🤖 NABVE" button at all — see
    # keyboards.admin_menu_keyboard's own docstring for why an unconfigured
    # NabveClient means no button, not a dead tap.
    nabve_enabled = use_cases.nabve_client is not None

    @router.message(Command("admin"))
    async def cmd_admin(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            texts.ADMIN_MENU_TEXT, reply_markup=keyboards.admin_menu_keyboard(nabve_enabled), parse_mode="HTML"
        )

    @router.message(Command("myid"))
    async def cmd_myid(message: Message) -> None:
        await message.answer(texts.my_id_text(message.from_user.id), parse_mode="HTML")
        await try_delete(message)

    @router.callback_query(AdminMenuCallback.filter(F.action == "back"))
    async def back_to_admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await render(callback, texts.ADMIN_MENU_TEXT, keyboards.admin_menu_keyboard(nabve_enabled))
        await callback.answer()

    # -- Stats ----------------------------------------------------------

    @router.callback_query(AdminMenuCallback.filter(F.action == "stats"))
    async def show_stats(callback: CallbackQuery) -> None:
        stats = await use_cases.order_service.get_stats()
        await render(callback, texts.admin_stats_text(stats, TARIFFS), keyboards.admin_back_keyboard())
        await callback.answer()

    # -- New orders list --------------------------------------------------

    @router.callback_query(AdminMenuCallback.filter(F.action == "list"))
    async def show_orders_list(callback: CallbackQuery) -> None:
        await _render_orders_page(callback, page=0)
        await callback.answer()

    @router.callback_query(AdminListCallback.filter())
    async def paginate_orders_list(callback: CallbackQuery, callback_data: AdminListCallback) -> None:
        await _render_orders_page(callback, page=callback_data.page)
        await callback.answer()

    async def _render_orders_page(callback: CallbackQuery, page: int) -> None:
        orders = await use_cases.order_service.list_unprocessed()
        total_pages = max((len(orders) + _ORDERS_PAGE_SIZE - 1) // _ORDERS_PAGE_SIZE, 1)
        page = max(0, min(page, total_pages - 1))
        start = page * _ORDERS_PAGE_SIZE
        page_orders = orders[start : start + _ORDERS_PAGE_SIZE]
        await render(
            callback,
            texts.admin_orders_list_text(page_orders, TARIFFS, page, total_pages),
            keyboards.admin_orders_list_keyboard(page, total_pages),
        )

    # -- Approve / reject a specific order --------------------------------

    @router.callback_query(AdminOrderCallback.filter(F.action == "approve"))
    async def approve_order(callback: CallbackQuery, callback_data: AdminOrderCallback, bot: Bot) -> None:
        order = await use_cases.order_service.confirm_payment(callback_data.order_id)
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(texts.admin_order_approved_note(order.id))
        await _notify_customer(bot, order.telegram_id, texts.CUSTOMER_PAYMENT_CONFIRMED)
        await callback.answer()

    @router.callback_query(AdminOrderCallback.filter(F.action == "reject"))
    async def reject_order(callback: CallbackQuery, callback_data: AdminOrderCallback, bot: Bot) -> None:
        order = await use_cases.order_service.reject_order(callback_data.order_id)
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(texts.admin_order_rejected_note(order.id))
        await _notify_customer(bot, order.telegram_id, texts.CUSTOMER_ORDER_REJECTED)
        await callback.answer()

    async def _notify_customer(bot: Bot, telegram_id: int, text: str) -> None:
        try:
            await bot.send_message(telegram_id, text, reply_markup=keyboards.back_to_main_keyboard(), parse_mode="HTML")
        except TelegramAPIError:
            logger.warning("Failed to notify customer %s", telegram_id)

    # -- Broadcast ----------------------------------------------------------

    @router.callback_query(AdminMenuCallback.filter(F.action == "broadcast"))
    async def start_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(BroadcastStates.waiting_for_message)
        await callback.message.answer(texts.ADMIN_BROADCAST_PROMPT, parse_mode="HTML")
        await callback.answer()

    @router.message(BroadcastStates.waiting_for_message)
    async def send_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
        await state.clear()
        users = await use_cases.list_users.execute()
        sent = 0
        for user in users:
            try:
                await bot.send_message(user.telegram_id, message.text)
                sent += 1
            except TelegramAPIError:
                logger.warning("Failed to broadcast to user %s", user.telegram_id)
        await message.answer(texts.admin_broadcast_result_text(sent, len(users)))
        await message.answer(
            texts.ADMIN_MENU_TEXT, reply_markup=keyboards.admin_menu_keyboard(nabve_enabled), parse_mode="HTML"
        )

    # -- Max seats management ----------------------------------------------

    @router.callback_query(AdminMenuCallback.filter(F.action == "slots"))
    async def show_slots(callback: CallbackQuery) -> None:
        slot = await use_cases.tariff_service.get_max_tariff_slot()
        await render(
            callback,
            texts.admin_slots_status_text(slot.total, slot.taken, slot.remaining),
            keyboards.admin_slots_keyboard(),
        )
        await callback.answer()

    @router.callback_query(AdminSlotsCallback.filter(F.action == "edit"))
    async def start_edit_slots(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(SlotsStates.waiting_for_new_total)
        await callback.message.answer(texts.ADMIN_SLOTS_PROMPT, parse_mode="HTML")
        await callback.answer()

    @router.message(SlotsStates.waiting_for_new_total)
    async def process_new_slots_total(message: Message, state: FSMContext) -> None:
        raw = (message.text or "").strip()
        if not raw.isdigit():
            await message.answer(texts.ADMIN_SLOTS_INVALID)
            return

        total = int(raw)
        await use_cases.tariff_service.set_max_tariff_total(total)
        await state.clear()
        await message.answer(texts.admin_slots_updated_text(total))
        await message.answer(
            texts.ADMIN_MENU_TEXT, reply_markup=keyboards.admin_menu_keyboard(nabve_enabled), parse_mode="HTML"
        )

    # -- Users: metrics, recent/new lists, lookup by username/phone -------

    @router.callback_query(AdminMenuCallback.filter(F.action == "users"))
    async def show_users_menu(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await render(callback, texts.ADMIN_USERS_MENU_TEXT, keyboards.admin_users_menu_keyboard())
        await callback.answer()

    @router.callback_query(AdminUsersCallback.filter(F.action == "recent"))
    async def show_recent_users(callback: CallbackQuery) -> None:
        users = await use_cases.list_recent_users.execute()
        await render(callback, texts.admin_recent_users_text(users), keyboards.admin_users_back_keyboard())
        await callback.answer()

    @router.callback_query(AdminUsersCallback.filter(F.action == "new"))
    async def show_new_users(callback: CallbackQuery) -> None:
        users = await use_cases.list_new_users.execute()
        await render(callback, texts.admin_new_users_text(users), keyboards.admin_users_back_keyboard())
        await callback.answer()

    @router.callback_query(AdminUsersCallback.filter(F.action == "find"))
    async def start_find_user(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(FindUserStates.waiting_for_query)
        await callback.message.answer(texts.ASK_USER_QUERY, parse_mode="HTML")
        await callback.answer()

    @router.message(FindUserStates.waiting_for_query)
    async def process_find_user(message: Message, state: FSMContext) -> None:
        await state.clear()
        user = await use_cases.find_user.execute(FindUserCommand(query=message.text or ""))
        if user is None:
            await message.answer(texts.USER_NOT_FOUND, reply_markup=keyboards.admin_users_back_keyboard())
        else:
            await message.answer(
                texts.find_user_result_text(user), reply_markup=keyboards.found_user_keyboard(user, admin_ids), parse_mode="HTML"
            )

    # -- Banned users list --------------------------------------------------

    @router.callback_query(AdminUsersCallback.filter(F.action == "banned"))
    async def show_banned_users(callback: CallbackQuery) -> None:
        users = await use_cases.list_banned_users.execute()
        await render(callback, texts.admin_banned_users_text(users), keyboards.admin_banned_users_keyboard(users))
        await callback.answer()

    # -- Reply to an incoming "write to us" message -------------------------

    @router.callback_query(ContactReplyCallback.filter())
    async def start_reply(callback: CallbackQuery, callback_data: ContactReplyCallback, state: FSMContext) -> None:
        await state.set_state(AdminReplyStates.waiting_for_reply)
        await state.update_data(target_user_id=callback_data.user_id)
        await callback.message.answer(texts.ASK_ADMIN_REPLY, parse_mode="HTML")
        await callback.answer()

    @router.message(AdminReplyStates.waiting_for_reply, F.sticker)
    async def send_reply_sticker(message: Message, state: FSMContext, bot: Bot) -> None:
        data = await state.get_data()
        await state.clear()
        try:
            await bot.send_message(data["target_user_id"], texts.ADMIN_REPLY_PREFIX, parse_mode="HTML")
            await bot.send_sticker(
                data["target_user_id"], message.sticker.file_id, reply_markup=keyboards.back_to_main_keyboard()
            )
            await use_cases.history_service.record_message(
                data["target_user_id"], texts.STICKER_HISTORY_PLACEHOLDER, from_admin=True
            )
            await message.answer(texts.ADMIN_REPLY_SENT, reply_markup=keyboards.admin_back_keyboard())
        except TelegramAPIError:
            await message.answer(texts.ADMIN_REPLY_FAILED, reply_markup=keyboards.admin_back_keyboard())

    @router.message(AdminReplyStates.waiting_for_reply)
    async def send_reply(message: Message, state: FSMContext, bot: Bot) -> None:
        reply_text = (message.text or "").strip()
        if not reply_text:
            await message.answer(texts.ASK_ADMIN_REPLY)
            return

        data = await state.get_data()
        await state.clear()
        try:
            await bot.send_message(
                data["target_user_id"],
                texts.user_reply_text(reply_text),
                reply_markup=keyboards.back_to_main_keyboard(),
                parse_mode="HTML",
            )
            await use_cases.history_service.record_message(data["target_user_id"], reply_text, from_admin=True)
            await message.answer(texts.ADMIN_REPLY_SENT, reply_markup=keyboards.admin_back_keyboard())
        except TelegramAPIError:
            await message.answer(texts.ADMIN_REPLY_FAILED, reply_markup=keyboards.admin_back_keyboard())

    # -- Ban / unban ----------------------------------------------------------
    # context tells the handler which screen to redraw afterward: "notify"
    # (incoming-message notification — swap keyboard, keep the message text),
    # "list" (🚫 Забаненные — re-render the list), "profile" (🔎 Найти result).

    @router.callback_query(AdminBanCallback.filter(F.action == "ban"))
    async def start_ban(callback: CallbackQuery, callback_data: AdminBanCallback) -> None:
        if callback_data.user_id in admin_ids:
            await callback.answer(texts.CANNOT_BAN_ADMIN, show_alert=True)
            return
        keyboard = keyboards.confirm_ban_keyboard(callback_data.user_id, callback_data.context)
        await callback.message.edit_reply_markup(reply_markup=keyboard)
        await callback.answer()

    @router.callback_query(AdminBanCallback.filter(F.action == "cancel"))
    async def cancel_ban(callback: CallbackQuery, callback_data: AdminBanCallback) -> None:
        if callback_data.context == "notify":
            await callback.message.edit_reply_markup(reply_markup=keyboards.contact_reply_keyboard(callback_data.user_id, admin_ids))
        else:
            user = await use_cases.get_user.execute(GetUserCommand(telegram_id=callback_data.user_id))
            if user is not None:
                await render(callback, texts.find_user_result_text(user), keyboards.found_user_keyboard(user, admin_ids))
        await callback.answer()

    @router.callback_query(AdminBanCallback.filter(F.action == "confirm_ban"))
    async def do_ban(callback: CallbackQuery, callback_data: AdminBanCallback) -> None:
        if callback_data.user_id in admin_ids:
            await callback.answer(texts.CANNOT_BAN_ADMIN, show_alert=True)
            return
        user = await use_cases.set_user_banned.execute(SetUserBannedCommand(telegram_id=callback_data.user_id, banned=True))
        name = user.full_name if user else str(callback_data.user_id)

        if callback_data.context == "notify":
            await callback.message.edit_reply_markup(reply_markup=keyboards.contact_unban_keyboard(callback_data.user_id))
        elif user is not None:
            await render(callback, texts.find_user_result_text(user), keyboards.found_user_keyboard(user, admin_ids))
        await callback.answer(texts.user_banned_toast(name))

    @router.callback_query(AdminBanCallback.filter(F.action == "unban"))
    async def do_unban(callback: CallbackQuery, callback_data: AdminBanCallback) -> None:
        user = await use_cases.set_user_banned.execute(SetUserBannedCommand(telegram_id=callback_data.user_id, banned=False))
        name = user.full_name if user else str(callback_data.user_id)

        if callback_data.context == "notify":
            await callback.message.edit_reply_markup(reply_markup=keyboards.contact_reply_keyboard(callback_data.user_id, admin_ids))
        elif callback_data.context == "list":
            users = await use_cases.list_banned_users.execute()
            await render(callback, texts.admin_banned_users_text(users), keyboards.admin_banned_users_keyboard(users))
        elif user is not None:
            await render(callback, texts.find_user_result_text(user), keyboards.found_user_keyboard(user, admin_ids))
        await callback.answer(texts.user_unbanned_toast(name))
