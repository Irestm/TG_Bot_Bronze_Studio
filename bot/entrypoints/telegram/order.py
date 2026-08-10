import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from bot.bootstrap import UseCases
from bot.domain.entities import Order, OrderStatus, Tariff
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import OrderCallback
from bot.entrypoints.telegram.render import render
from bot.entrypoints.telegram.states.order_states import OrderStates
from bot.service_layer.order_service import CreateOrderCommand
from bot.service_layer.use_cases import SaveUserPhoneCommand

router = Router(name="order")

logger = logging.getLogger(__name__)


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """FSM flow shared by every tariff (Base/Pro/Max/Individual):
    name -> contact -> comment -> confirmation -> order created + payment stub.

    For Tariff.INDIVIDUAL the "comment" step is repurposed to ask for a
    preferred time slot and becomes required instead of skippable.
    """

    @router.callback_query(OrderCallback.filter(F.action == "start"))
    async def start_order(callback: CallbackQuery, callback_data: OrderCallback, state: FSMContext) -> None:
        await state.set_data({"tariff": callback_data.tariff})
        await state.set_state(OrderStates.waiting_for_name)
        await callback.message.answer(texts.ASK_NAME, parse_mode="HTML")
        await callback.answer()

    @router.message(OrderStates.waiting_for_name)
    async def process_name(message: Message, state: FSMContext) -> None:
        name = (message.text or "").strip()
        if not name:
            await message.answer(texts.INVALID_NAME)
            return
        await state.update_data(name=name)
        await state.set_state(OrderStates.waiting_for_contact)
        await message.answer(texts.ASK_CONTACT, reply_markup=keyboards.request_contact_keyboard())

    @router.message(OrderStates.waiting_for_contact, F.contact)
    async def process_contact_shared(message: Message, state: FSMContext) -> None:
        if message.contact.user_id == message.from_user.id:
            # Only store it if it's their own contact, not one they forwarded from someone else.
            await use_cases.save_user_phone.execute(
                SaveUserPhoneCommand(telegram_id=message.from_user.id, phone=message.contact.phone_number)
            )
        await _save_contact_and_advance(message, state, message.contact.phone_number)

    @router.message(OrderStates.waiting_for_contact, F.text)
    async def process_contact_typed(message: Message, state: FSMContext) -> None:
        contact = (message.text or "").strip()
        if len(contact) < 3:
            await message.answer(texts.INVALID_CONTACT)
            return
        await _save_contact_and_advance(message, state, contact)

    @router.message(OrderStates.waiting_for_contact)
    async def process_contact_invalid(message: Message) -> None:
        await message.answer(texts.INVALID_CONTACT)

    async def _save_contact_and_advance(message: Message, state: FSMContext, contact: str) -> None:
        await state.update_data(contact=contact)
        data = await state.get_data()
        tariff = Tariff(data["tariff"])
        await state.set_state(OrderStates.waiting_for_comment)

        await message.answer(texts.CONTACT_RECEIVED, reply_markup=ReplyKeyboardRemove())
        if tariff == Tariff.INDIVIDUAL:
            await message.answer(texts.ASK_INDIVIDUAL_TIME)
        else:
            await message.answer(texts.ASK_COMMENT, reply_markup=keyboards.skip_comment_keyboard())

    @router.message(OrderStates.waiting_for_comment)
    async def process_comment(message: Message, state: FSMContext) -> None:
        comment = (message.text or "").strip()
        data = await state.get_data()
        tariff = Tariff(data["tariff"])

        if tariff == Tariff.INDIVIDUAL and not comment:
            await message.answer(texts.INVALID_TIME)
            return

        await state.update_data(comment=comment or None)
        await _show_confirmation(message.answer, state)

    @router.callback_query(OrderStates.waiting_for_comment, OrderCallback.filter(F.action == "skip_comment"))
    async def skip_comment(callback: CallbackQuery, state: FSMContext) -> None:
        await state.update_data(comment=None)
        await callback.answer()
        await _show_confirmation(callback.message.answer, state)

    async def _show_confirmation(send, state: FSMContext) -> None:
        data = await state.get_data()
        tariff = Tariff(data["tariff"])
        preview = Order(
            telegram_id=0,
            tariff=tariff,
            name=data["name"],
            contact=data["contact"],
            comment=data.get("comment"),
        )
        info = use_cases.tariff_service.get_info(tariff)
        await state.set_state(OrderStates.confirmation)
        await send(
            texts.order_confirmation_text(preview, info),
            reply_markup=keyboards.order_confirmation_keyboard(),
            parse_mode="HTML",
        )

    @router.callback_query(OrderStates.confirmation, OrderCallback.filter(F.action == "confirm"))
    async def confirm_order(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
        data = await state.get_data()
        tariff = Tariff(data["tariff"])

        order = await use_cases.order_service.create_order(
            CreateOrderCommand(
                telegram_id=callback.from_user.id,
                tariff=tariff,
                name=data["name"],
                contact=data["contact"],
                comment=data.get("comment"),
            )
        )
        await state.clear()

        if order.status == OrderStatus.WAITLIST:
            await callback.message.answer(
                texts.WAITLIST_MESSAGE, reply_markup=keyboards.back_to_main_keyboard(), parse_mode="HTML"
            )
        else:
            await use_cases.payment_service.create_payment_stub(order.id)
            await callback.message.answer(
                texts.PAYMENT_STUB_MESSAGE, reply_markup=keyboards.back_to_main_keyboard(), parse_mode="HTML"
            )

        await _notify_admins(bot, order, admin_ids)
        await callback.answer()

    @router.callback_query(OrderStates.confirmation, OrderCallback.filter(F.action == "edit"))
    async def edit_order(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(OrderStates.waiting_for_name)
        await callback.message.answer(texts.ASK_NAME, parse_mode="HTML")
        await callback.answer()

    @router.callback_query(OrderStates.confirmation, OrderCallback.filter(F.action == "cancel"))
    async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        combined_text = f"{texts.ORDER_CANCELLED_TEXT}\n\n{texts.WELCOME_TEXT}"
        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(callback.from_user.id)
        await render(callback, combined_text, keyboards.main_menu_keyboard(groups, show_history))
        await callback.answer()

    async def _notify_admins(bot: Bot, order: Order, admin_ids: list[int]) -> None:
        info = use_cases.tariff_service.get_info(order.tariff)
        text = texts.admin_new_order_notification(order, info)
        keyboard = keyboards.admin_order_notification_keyboard(order)
        for admin_id in admin_ids:
            try:
                await bot.send_message(admin_id, text, reply_markup=keyboard, parse_mode="HTML")
            except TelegramAPIError:
                logger.warning("Failed to notify admin %s about order #%s", admin_id, order.id)
