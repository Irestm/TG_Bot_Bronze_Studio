from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import FaqCallback, MenuCallback
from bot.entrypoints.telegram.render import render

router = Router(name="faq")

_FAQ_BY_ID = {question_id: (question, answer) for question_id, question, answer in texts.FAQ_ITEMS}


def register_handlers(router: Router, use_cases: UseCases) -> None:
    @router.callback_query(MenuCallback.filter(F.action == "faq"))
    async def show_faq_list(callback: CallbackQuery) -> None:
        await render(callback, texts.FAQ_LIST_TEXT, keyboards.faq_list_keyboard())
        await callback.answer()

    @router.callback_query(FaqCallback.filter(F.action == "open"))
    async def show_faq_answer(callback: CallbackQuery, callback_data: FaqCallback) -> None:
        question, answer = _FAQ_BY_ID[callback_data.question_id]
        await render(callback, texts.faq_answer_text(question, answer), keyboards.faq_answer_keyboard())
        await callback.answer()

    @router.callback_query(FaqCallback.filter(F.action == "back"))
    async def back_to_faq_list(callback: CallbackQuery) -> None:
        await render(callback, texts.FAQ_LIST_TEXT, keyboards.faq_list_keyboard())
        await callback.answer()
