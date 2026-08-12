import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.adapters.nabve_client import NabveClientError
from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import (
    AdminMenuCallback,
    NabveConfirmCallback,
    NabveMenuCallback,
    NabvePluginCallback,
)
from bot.entrypoints.telegram.render import render
from bot.entrypoints.telegram.states.nabve_states import AskNabveStates

router = Router(name="nabve")

logger = logging.getLogger(__name__)


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """Only registered from main.py when use_cases.nabve_client is not None
    (see bot/bootstrap.py — it's None unless NABVE_BASE_URL/NABVE_API_TOKEN
    are both set), so `client` below is never actually None in practice;
    asserted rather than silently no-op'd so a future wiring mistake fails
    loudly instead of pretending the feature works."""
    client = use_cases.nabve_client
    assert client is not None, "nabve.register_handlers called without a configured NabveClient"

    router.message.filter(F.from_user.id.in_(admin_ids))
    router.callback_query.filter(F.from_user.id.in_(admin_ids))

    @router.callback_query(AdminMenuCallback.filter(F.action == "nabve"))
    async def open_nabve_menu(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await render(callback, texts.NABVE_MENU_TEXT, keyboards.nabve_menu_keyboard())
        await callback.answer()

    # -- Status --------------------------------------------------------

    @router.callback_query(NabveMenuCallback.filter(F.action == "status"))
    async def show_status(callback: CallbackQuery) -> None:
        try:
            status = await client.get_status()
            await render(callback, texts.nabve_status_text(status), keyboards.nabve_back_keyboard())
        except NabveClientError as exc:
            logger.warning("NABVE1 status request failed: %s", exc)
            await render(callback, texts.nabve_unreachable_text(str(exc)), keyboards.nabve_back_keyboard())
        await callback.answer()

    # -- Ask (free-text command bridge) ---------------------------------

    @router.callback_query(NabveMenuCallback.filter(F.action == "ask"))
    async def start_ask(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(AskNabveStates.waiting_for_text)
        await callback.message.answer(texts.ASK_NABVE_PROMPT, parse_mode="HTML")
        await callback.answer()

    @router.message(AskNabveStates.waiting_for_text)
    async def process_ask(message: Message, state: FSMContext) -> None:
        await state.clear()
        text = (message.text or "").strip()
        if not text:
            await message.answer(texts.ASK_NABVE_PROMPT, parse_mode="HTML")
            await state.set_state(AskNabveStates.waiting_for_text)
            return

        try:
            reply = await client.ask(text)
        except NabveClientError as exc:
            logger.warning("NABVE1 ask() failed: %s", exc)
            await message.answer(texts.nabve_unreachable_text(str(exc)), parse_mode="HTML")
            return

        if reply.status == "confirmation_required" and reply.token:
            await message.answer(
                texts.nabve_reply_text(reply), reply_markup=keyboards.nabve_confirm_keyboard(reply.token)
            )
        else:
            await message.answer(texts.nabve_reply_text(reply), reply_markup=keyboards.nabve_back_keyboard())

    @router.callback_query(NabveConfirmCallback.filter())
    async def process_confirm(callback: CallbackQuery, callback_data: NabveConfirmCallback) -> None:
        try:
            reply = await client.confirm(callback_data.token, approved=bool(callback_data.approved))
            await render(callback, texts.nabve_reply_text(reply), keyboards.nabve_back_keyboard())
        except NabveClientError as exc:
            logger.warning("NABVE1 confirm() failed: %s", exc)
            await render(callback, texts.nabve_unreachable_text(str(exc)), keyboards.nabve_back_keyboard())
        await callback.answer()

    # -- Plugins awaiting review -----------------------------------------

    @router.callback_query(NabveMenuCallback.filter(F.action == "plugins"))
    async def show_plugin_list(callback: CallbackQuery) -> None:
        try:
            suggestions = await client.list_plugin_suggestions()
            await render(
                callback, texts.nabve_plugin_list_text(suggestions), keyboards.nabve_plugin_list_keyboard(suggestions)
            )
        except NabveClientError as exc:
            logger.warning("NABVE1 list_plugin_suggestions() failed: %s", exc)
            await render(callback, texts.nabve_unreachable_text(str(exc)), keyboards.nabve_back_keyboard())
        await callback.answer()

    @router.callback_query(NabvePluginCallback.filter(F.action == "show_code"))
    async def show_plugin_card(callback: CallbackQuery, callback_data: NabvePluginCallback) -> None:
        try:
            suggestions = await client.list_plugin_suggestions()
            suggestion = next((s for s in suggestions if s.id == callback_data.suggestion_id), None)
            code = await client.get_plugin_code(callback_data.suggestion_id)
        except NabveClientError as exc:
            logger.warning("NABVE1 get_plugin_code() failed: %s", exc)
            await render(callback, texts.nabve_unreachable_text(str(exc)), keyboards.nabve_back_keyboard())
            await callback.answer()
            return

        if suggestion is not None:
            await callback.message.answer(texts.nabve_plugin_card_text(suggestion), parse_mode="HTML")
        await callback.message.answer(
            texts.nabve_plugin_code_text(code),
            reply_markup=keyboards.nabve_plugin_card_keyboard(callback_data.suggestion_id),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(NabvePluginCallback.filter(F.action == "approve"))
    async def approve_plugin(callback: CallbackQuery, callback_data: NabvePluginCallback) -> None:
        try:
            await client.approve_plugin(callback_data.suggestion_id)
            await callback.message.answer(texts.NABVE_PLUGIN_APPROVED, reply_markup=keyboards.nabve_back_keyboard())
        except NabveClientError as exc:
            logger.warning("NABVE1 approve_plugin() failed: %s", exc)
            await callback.message.answer(texts.nabve_unreachable_text(str(exc)), parse_mode="HTML")
        await callback.answer()

    @router.callback_query(NabvePluginCallback.filter(F.action == "reject"))
    async def reject_plugin(callback: CallbackQuery, callback_data: NabvePluginCallback) -> None:
        try:
            await client.reject_plugin(callback_data.suggestion_id)
            await callback.message.answer(texts.NABVE_PLUGIN_REJECTED, reply_markup=keyboards.nabve_back_keyboard())
        except NabveClientError as exc:
            logger.warning("NABVE1 reject_plugin() failed: %s", exc)
            await callback.message.answer(texts.nabve_unreachable_text(str(exc)), parse_mode="HTML")
        await callback.answer()
