from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import AdminMenuCallback
from bot.entrypoints.telegram.states.menu_builder_states import MediaIdStates

router = Router(name="admin_tools")


def register_handlers(router: Router, use_cases: UseCases, admin_ids: list[int]) -> None:
    """Dev utility: reply with the file_id of any sticker/photo/video an admin
    sends, so they don't have to dig it out of code/logs to build menu content."""

    router.message.filter(F.from_user.id.in_(admin_ids))
    router.callback_query.filter(F.from_user.id.in_(admin_ids))

    @router.callback_query(AdminMenuCallback.filter(F.action == "tools"))
    async def start_tools(callback: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(MediaIdStates.listening)
        await callback.message.edit_text(texts.ADMIN_TOOLS_PROMPT, reply_markup=keyboards.admin_tools_keyboard(), parse_mode="HTML")
        await callback.answer()

    @router.message(MediaIdStates.listening, F.sticker)
    async def reply_sticker_id(message: Message) -> None:
        await message.answer(texts.admin_tools_sticker_id(message.sticker.file_id), parse_mode="HTML")

    @router.message(MediaIdStates.listening, F.photo)
    async def reply_photo_id(message: Message) -> None:
        await message.answer(texts.admin_tools_photo_id(message.photo[-1].file_id), parse_mode="HTML")

    @router.message(MediaIdStates.listening, F.video)
    async def reply_video_id(message: Message) -> None:
        await message.answer(texts.admin_tools_video_id(message.video.file_id), parse_mode="HTML")
