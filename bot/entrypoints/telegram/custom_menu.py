from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.bootstrap import UseCases
from bot.domain.entities import ContentItemType, MenuContentItem
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import CustomMenuCallback
from bot.entrypoints.telegram.render import render

router = Router(name="custom_menu")


def register_handlers(router: Router, use_cases: UseCases) -> None:
    """Public side of the admin-built menu: groups/buttons the owner created
    via the constructor (bot.entrypoints.telegram.menu_builder), appended to
    the main menu keyboard by handlers.py."""

    menu_service = use_cases.menu_service

    @router.callback_query(CustomMenuCallback.filter(F.action == "open_group"))
    async def open_group(callback: CallbackQuery, callback_data: CustomMenuCallback) -> None:
        group = await menu_service.get_group(callback_data.group_id)
        if group is None:
            groups = await menu_service.list_groups()
            show_history = await use_cases.history_service.has_history(callback.from_user.id)
            await render(callback, texts.WELCOME_TEXT, keyboards.main_menu_keyboard(groups, show_history))
            await callback.answer()
            return

        buttons = await menu_service.list_buttons(group.id)
        if not buttons:
            await render(callback, texts.CUSTOM_GROUP_EMPTY, keyboards.back_to_main_keyboard())
        else:
            await render(callback, texts.custom_group_text(group), keyboards.custom_group_keyboard(group.id, buttons))
        await callback.answer()

    @router.callback_query(CustomMenuCallback.filter(F.action == "open_button"))
    async def open_button(callback: CallbackQuery, callback_data: CustomMenuCallback) -> None:
        items = await menu_service.get_button_content(callback_data.button_id)
        await callback.answer()

        if not items:
            await callback.message.answer(texts.CUSTOM_GROUP_EMPTY, reply_markup=keyboards.back_to_custom_group_keyboard(callback_data.group_id))
            return

        for index, item in enumerate(items):
            is_last = index == len(items) - 1
            markup = keyboards.back_to_custom_group_keyboard(callback_data.group_id) if is_last else None
            await _send_content_item(callback, item, markup)

    async def _send_content_item(callback: CallbackQuery, item: MenuContentItem, markup) -> None:
        if item.content_type == ContentItemType.TEXT:
            await callback.message.answer(item.text or "", reply_markup=markup, parse_mode="HTML")
        elif item.content_type == ContentItemType.PHOTO:
            await callback.message.answer_photo(item.file_id, caption=item.text, reply_markup=markup, parse_mode="HTML")
        elif item.content_type == ContentItemType.VIDEO:
            await callback.message.answer_video(item.file_id, caption=item.text, reply_markup=markup, parse_mode="HTML")
        elif item.content_type == ContentItemType.STICKER:
            await callback.message.answer_sticker(item.file_id, reply_markup=markup)
