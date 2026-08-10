from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.bootstrap import UseCases
from bot.domain.entities import Tariff
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import MenuCallback, TariffCallback
from bot.entrypoints.telegram.render import render, reveal

router = Router(name="tariffs")


def register_handlers(router: Router, use_cases: UseCases) -> None:
    @router.callback_query(MenuCallback.filter(F.action == "tariffs"))
    async def show_tariffs(callback: CallbackQuery) -> None:
        max_slot = await use_cases.tariff_service.get_max_tariff_slot()
        paid_tariffs = use_cases.tariff_service.list_paid_tariffs()
        await render(
            callback,
            texts.TARIFFS_LIST_TEXT,
            keyboards.tariffs_list_keyboard(paid_tariffs, max_slot.remaining),
        )
        await callback.answer()

    @router.callback_query(TariffCallback.filter())
    async def show_tariff_card(callback: CallbackQuery, callback_data: TariffCallback) -> None:
        tariff = Tariff(callback_data.tariff)
        info = use_cases.tariff_service.get_info(tariff)
        free_slot = await use_cases.tariff_service.get_free_consultation_slot()

        if tariff == Tariff.MAX:
            max_slot = await use_cases.tariff_service.get_max_tariff_slot()
            card_text = texts.tariff_card_text(info, free_slot.remaining, max_slot.remaining)
            slots_available = max_slot.is_available
        else:
            card_text = texts.tariff_card_text(info, free_slot.remaining)
            slots_available = True

        await callback.answer()
        await reveal(
            callback, texts.CARD_REVEAL_STICKER_ID, card_text, keyboards.tariff_card_keyboard(info, slots_available)
        )
