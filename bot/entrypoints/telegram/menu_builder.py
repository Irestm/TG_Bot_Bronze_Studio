from typing import Awaitable, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from bot.bootstrap import UseCases
from bot.domain.entities import ContentItemType
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import AdminMenuCallback, MenuButtonCallback, MenuGroupCallback
from bot.entrypoints.telegram.render import render
from bot.entrypoints.telegram.states.menu_builder_states import MenuBuilderStates
from bot.service_layer.menu_service import ContentItemDraft

router = Router(name="menu_builder")

Send = Callable[[str, InlineKeyboardMarkup | None], Awaitable[None]]


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """In-bot constructor for the groups/buttons regular users see appended to
    the main menu. Groups and buttons are plain CRUD; a button's content
    (text/photo/video/sticker, in order) is collected over several messages
    and saved as one unit when the admin taps "Готово"."""

    router.message.filter(F.from_user.id.in_(admin_ids))
    router.callback_query.filter(F.from_user.id.in_(admin_ids))

    menu_service = use_cases.menu_service

    # -- Groups list ----------------------------------------------------------

    async def _show_groups(send: Send) -> None:
        groups = await menu_service.list_groups()
        await send(texts.MENU_BUILDER_GROUPS_TEXT, keyboards.menu_groups_keyboard(groups))

    @router.callback_query(AdminMenuCallback.filter(F.action == "menu_builder"))
    async def open_builder(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await _show_groups(lambda text, markup: render(callback, text, markup))
        await callback.answer()

    @router.callback_query(MenuGroupCallback.filter(F.action == "list"))
    async def back_to_groups(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await _show_groups(lambda text, markup: render(callback, text, markup))
        await callback.answer()

    # -- Add group ------------------------------------------------------------

    @router.callback_query(MenuGroupCallback.filter(F.action == "add"))
    async def start_add_group(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(MenuBuilderStates.waiting_for_group_title)
        await callback.message.answer(texts.ASK_GROUP_TITLE, parse_mode="HTML")
        await callback.answer()

    @router.message(MenuBuilderStates.waiting_for_group_title)
    async def process_group_title(message: Message, state: FSMContext) -> None:
        title = (message.text or "").strip()
        if not title:
            await message.answer(texts.ASK_GROUP_TITLE)
            return
        await menu_service.create_group(title)
        await state.clear()
        await _show_groups(lambda text, markup: message.answer(text, reply_markup=markup, parse_mode="HTML"))

    # -- Group screen -----------------------------------------------------------

    async def _show_group_screen(send: Send, group_id: int) -> None:
        group = await menu_service.get_group(group_id)
        if group is None:
            await send(texts.GROUP_NOT_FOUND, keyboards.menu_groups_keyboard(await menu_service.list_groups()))
            return
        buttons = await menu_service.list_buttons(group_id)
        await send(texts.menu_group_screen_text(group, buttons), keyboards.menu_group_screen_keyboard(group, buttons))

    @router.callback_query(MenuGroupCallback.filter(F.action == "open"))
    async def open_group(callback: CallbackQuery, callback_data: MenuGroupCallback, state: FSMContext) -> None:
        await state.clear()
        await _show_group_screen(lambda text, markup: render(callback, text, markup), callback_data.group_id)
        await callback.answer()

    @router.callback_query(MenuGroupCallback.filter(F.action == "rename"))
    async def start_rename_group(callback: CallbackQuery, callback_data: MenuGroupCallback, state: FSMContext) -> None:
        await state.set_state(MenuBuilderStates.waiting_for_group_rename)
        await state.update_data(group_id=callback_data.group_id)
        await callback.message.answer(texts.ASK_GROUP_RENAME, parse_mode="HTML")
        await callback.answer()

    @router.message(MenuBuilderStates.waiting_for_group_rename)
    async def process_group_rename(message: Message, state: FSMContext) -> None:
        title = (message.text or "").strip()
        if not title:
            await message.answer(texts.ASK_GROUP_RENAME)
            return
        data = await state.get_data()
        await menu_service.rename_group(data["group_id"], title)
        await state.clear()
        await _show_group_screen(
            lambda text, markup: message.answer(text, reply_markup=markup, parse_mode="HTML"), data["group_id"]
        )

    @router.callback_query(MenuGroupCallback.filter(F.action == "delete"))
    async def confirm_delete_group(callback: CallbackQuery, callback_data: MenuGroupCallback) -> None:
        group = await menu_service.get_group(callback_data.group_id)
        if group is None:
            await callback.answer()
            return
        await render(
            callback,
            texts.confirm_delete_group_text(group),
            keyboards.confirm_delete_group_keyboard(group.id),
        )
        await callback.answer()

    @router.callback_query(MenuGroupCallback.filter(F.action == "confirm_delete"))
    async def delete_group(callback: CallbackQuery, callback_data: MenuGroupCallback) -> None:
        await menu_service.delete_group(callback_data.group_id)
        await _show_groups(lambda text, markup: render(callback, text, markup))
        await callback.answer()

    # -- Add button + content collection -----------------------------------------

    @router.callback_query(MenuButtonCallback.filter(F.action == "add"))
    async def start_add_button(callback: CallbackQuery, callback_data: MenuButtonCallback, state: FSMContext) -> None:
        await state.set_state(MenuBuilderStates.waiting_for_button_title)
        await state.update_data(group_id=callback_data.group_id)
        await callback.message.answer(texts.ASK_BUTTON_TITLE, parse_mode="HTML")
        await callback.answer()

    @router.message(MenuBuilderStates.waiting_for_button_title)
    async def process_button_title(message: Message, state: FSMContext) -> None:
        title = (message.text or "").strip()
        if not title:
            await message.answer(texts.ASK_BUTTON_TITLE)
            return
        data = await state.get_data()
        button = await menu_service.create_button(data["group_id"], title)
        await _start_content_collection(message.answer, state, group_id=data["group_id"], button_id=button.id, is_new=True)

    async def _start_content_collection(
        send: Callable[..., Awaitable[Message]], state: FSMContext, group_id: int, button_id: int, is_new: bool
    ) -> None:
        await state.set_state(MenuBuilderStates.waiting_for_button_content)
        await state.update_data(group_id=group_id, button_id=button_id, is_new=is_new, items=[])
        await send(texts.ASK_BUTTON_CONTENT, reply_markup=keyboards.content_collection_keyboard(group_id, button_id), parse_mode="HTML")

    @router.message(MenuBuilderStates.waiting_for_button_content)
    async def collect_content_item(message: Message, state: FSMContext) -> None:
        if message.sticker:
            item = {"content_type": ContentItemType.STICKER.value, "file_id": message.sticker.file_id, "text": None}
        elif message.photo:
            item = {"content_type": ContentItemType.PHOTO.value, "file_id": message.photo[-1].file_id, "text": message.html_text}
        elif message.video:
            item = {"content_type": ContentItemType.VIDEO.value, "file_id": message.video.file_id, "text": message.html_text}
        elif message.text:
            item = {"content_type": ContentItemType.TEXT.value, "file_id": None, "text": message.html_text}
        else:
            await message.answer(texts.ASK_BUTTON_CONTENT, parse_mode="HTML")
            return

        data = await state.get_data()
        items = data.get("items", [])
        items.append(item)
        await state.update_data(items=items)

        await message.answer(
            texts.CONTENT_ITEM_ADDED.format(count=len(items)),
            reply_markup=keyboards.content_collection_keyboard(data["group_id"], data["button_id"]),
        )

    @router.callback_query(MenuBuilderStates.waiting_for_button_content, MenuButtonCallback.filter(F.action == "done_content"))
    async def finish_content_collection(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        drafts = [
            ContentItemDraft(content_type=ContentItemType(item["content_type"]), text=item["text"], file_id=item["file_id"])
            for item in data.get("items", [])
        ]
        await menu_service.set_button_content(data["button_id"], drafts)
        await state.clear()
        await _show_button_screen(lambda text, markup: callback.message.answer(text, reply_markup=markup, parse_mode="HTML"), data["group_id"], data["button_id"])
        await callback.answer()

    @router.callback_query(MenuBuilderStates.waiting_for_button_content, MenuButtonCallback.filter(F.action == "cancel_content"))
    async def cancel_content_collection(callback: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        is_new = data.get("is_new", False)
        group_id, button_id = data["group_id"], data["button_id"]
        await state.clear()

        if is_new:
            await menu_service.delete_button(button_id)
            await _show_group_screen(lambda text, markup: callback.message.answer(text, reply_markup=markup, parse_mode="HTML"), group_id)
        else:
            await _show_button_screen(lambda text, markup: callback.message.answer(text, reply_markup=markup, parse_mode="HTML"), group_id, button_id)
        await callback.answer()

    # -- Button screen --------------------------------------------------------

    async def _show_button_screen(send: Send, group_id: int, button_id: int) -> None:
        button = await menu_service.get_button(button_id)
        if button is None:
            await _show_group_screen(send, group_id)
            return
        content_items = await menu_service.get_button_content(button_id)
        await send(texts.menu_button_screen_text(button, len(content_items)), keyboards.menu_button_screen_keyboard(group_id, button_id))

    @router.callback_query(MenuButtonCallback.filter(F.action == "open"))
    async def open_button(callback: CallbackQuery, callback_data: MenuButtonCallback, state: FSMContext) -> None:
        await state.clear()
        await _show_button_screen(lambda text, markup: render(callback, text, markup), callback_data.group_id, callback_data.button_id)
        await callback.answer()

    @router.callback_query(MenuButtonCallback.filter(F.action == "rename"))
    async def start_rename_button(callback: CallbackQuery, callback_data: MenuButtonCallback, state: FSMContext) -> None:
        await state.set_state(MenuBuilderStates.waiting_for_button_rename)
        await state.update_data(group_id=callback_data.group_id, button_id=callback_data.button_id)
        await callback.message.answer(texts.ASK_BUTTON_RENAME, parse_mode="HTML")
        await callback.answer()

    @router.message(MenuBuilderStates.waiting_for_button_rename)
    async def process_button_rename(message: Message, state: FSMContext) -> None:
        title = (message.text or "").strip()
        if not title:
            await message.answer(texts.ASK_BUTTON_RENAME)
            return
        data = await state.get_data()
        await menu_service.rename_button(data["button_id"], title)
        await state.clear()
        await _show_button_screen(
            lambda text, markup: message.answer(text, reply_markup=markup, parse_mode="HTML"), data["group_id"], data["button_id"]
        )

    @router.callback_query(MenuButtonCallback.filter(F.action == "edit_content"))
    async def start_edit_content(callback: CallbackQuery, callback_data: MenuButtonCallback, state: FSMContext) -> None:
        await _start_content_collection(
            callback.message.answer, state, group_id=callback_data.group_id, button_id=callback_data.button_id, is_new=False
        )
        await callback.answer()

    @router.callback_query(MenuButtonCallback.filter(F.action == "delete"))
    async def confirm_delete_button(callback: CallbackQuery, callback_data: MenuButtonCallback) -> None:
        button = await menu_service.get_button(callback_data.button_id)
        if button is None:
            await callback.answer()
            return
        await render(
            callback,
            texts.confirm_delete_button_text(button),
            keyboards.confirm_delete_button_keyboard(callback_data.group_id, callback_data.button_id),
        )
        await callback.answer()

    @router.callback_query(MenuButtonCallback.filter(F.action == "confirm_delete"))
    async def delete_button(callback: CallbackQuery, callback_data: MenuButtonCallback) -> None:
        await menu_service.delete_button(callback_data.button_id)
        await _show_group_screen(lambda text, markup: render(callback, text, markup), callback_data.group_id)
        await callback.answer()
