from aiogram.types import Message, CallbackQuery,InputMediaPhoto
from aiogram import Router, F

import Bronze.keyboards as kb

router = Router()

@router.message(F.text == "Нігті 💅")
async def manicure_menu(message: Message):
    await message.answer_sticker(
        "CAACAgIAAxkBAAPgaMcTNM7YwNp92zfEiKNC8ugU4XoAAr4FAAI_lcwKm48CiF1LBy02BA",
        reply_markup=kb.manicure_service
    )

@router.callback_query(F.data == 'manicure_price')
async def show_manicure_price(callback: CallbackQuery):
    with open("../Text_price/Manicure", "r", encoding="utf-8") as f:
        price_text = f.read()
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Що бажаєте далі? 😏", reply_markup=kb.record_selection)
    await callback.answer()

@router.callback_query(F.data == "example_manicure")
async def send_multiple_photos(callback: CallbackQuery):
    file_ids = [
        "AgACAgIAAxkBAAIEw2jLHNe55aQM-rnKiBw_DKCT77gSAAKl-jEbsI9ZSqsFVgixXuiJAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAIEx2jLHNcpcQNx--nZ4BYYnyn851JqAAKk-jEbsI9ZSlMUVpmN7H6tAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAIExGjLHNdXdoaG5cxtJapdBaK4spOtAAKm-jEbsI9ZSjDvXju2RX3ZAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAIEyWjLHNdBj15fqFdBwbBkmsH2uaa8AAKg-jEbsI9ZSmEOniB6W4MDAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAIExmjLHNftmOCRUJD0AAFCz6Bthe9lAQACo_oxG7CPWUohZktSKkbxDgEAAwIAA3kAAzYE",
        "AgACAgIAAxkBAAIExWjLHNcAAaLeyLlKSBa9yZZ_BERX_gACovoxG7CPWUrBe973JIIHcQEAAwIAA3kAAzYE",
        "AgACAgIAAxkBAAIEyGjLHNcdZiBmvgWabwHHjyDl19NyAAKh-jEbsI9ZSh-7W-hBguroAQADAgADeQADNgQ"
    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media,

    )
    await callback.message.answer("Записатись можна по кнопці нижще 👇:", reply_markup=kb.services)
    await callback.answer()