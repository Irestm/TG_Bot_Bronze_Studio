from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.bootstrap import UseCases
from bot.domain.entities import Tariff
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import MenuCallback
from bot.entrypoints.telegram.render import reveal

router = Router(name="individual")


def register_handlers(router: Router, use_cases: UseCases) -> None:
    @router.callback_query(MenuCallback.filter(F.action == "individual"))
    async def show_individual(callback: CallbackQuery) -> None:
        info = use_cases.tariff_service.get_info(Tariff.INDIVIDUAL)
        await callback.answer()
        await reveal(
            callback, texts.CARD_REVEAL_STICKER_ID, texts.individual_card_text(info), keyboards.individual_keyboard(info)
        )
