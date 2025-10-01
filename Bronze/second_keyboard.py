from aiogram.types import Message,InputMediaPhoto
from aiogram import Router, F



import Bronze.keyboards as kb

router = Router()


@router.message(F.text == "Новини та Вигода❗")
async def plus_funktion(message: Message):
    await message.answer("Вітаємо в додатковому меню послуг😼")
    await message.answer_sticker(
        "CAACAgIAAxkBAAP_aNGjkFjoAAGgx2Ujxd1LZtqFCEM7AALMCwAChwABcEtw1gosFmE9OjYE",
        reply_markup = kb.services_2
    )


@router.message(F.text == "Наш сайт🌐")
async def cmd_help(message: Message):
    await message.answer('При труднощах - можете відвідати наш сайт 😢: https://www.bronze-beauty.com.ua/',
    reply_markup = kb.services_2
    )

@router.message(F.text == "На першу клавіатуру 1️⃣")
async def plus_funktion(message: Message):
    await message.answer_sticker(
        "CAACAgIAAxkBAAIBA2jRqYV1C-AzYgWPs4xSz30dLPmdAAKdBwACRvusBPwonQK1DFRGNgQ")
    await message.answer("З поверненням 😉\nЧекаємо на ваш вибір:",
        reply_markup = kb.services)

@router.message(F.text == "Де припаркуватись🏎️:")
async def parking(message: Message):
    file_ids = [
        "AgACAgIAAxkBAAIG02jRrWCGhuBFD2R6lC3SDsAIYzzeAAL0-TEbP-6ISuxTLGFVftgoAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAIG0mjRrWBK4n95-PIeMzxhVdPgUG9RAALz-TEbP-6ISkJRyydj2N2kAQADAgADeQADNgQ"
    ]

    media = [InputMediaPhoto(media = f_id) for f_id in file_ids]
    await message.bot.send_media_group(
        chat_id = message.chat.id,
        media=media
    )
    await message.answer("Локація найближщої парковки🚘:https://surl.lu/pcjrhv",
        reply_markup = kb.services_2)