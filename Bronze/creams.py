from aiogram.types import Message, ReplyKeyboardRemove, InputMediaPhoto,CallbackQuery
from aiogram import Router, F

import asyncio
import Bronze.keyboards as kb

router = Router()


@router.message(F.text == "Креми🧴")
async def registration(message: Message):
    # Стикер
    await message.answer_sticker(
        "CAACAgIAAxkBAAIBB2jS3vTy5mvz1sQ3bmKBJ-AFTj7SAAL-KQACVpxAS90lb13avzRMNgQ",
        reply_markup=ReplyKeyboardRemove()
    )

    # Список фото
    file_ids = [
        "AgACAgIAAxkBAAII9WjUB2kaDg0ca5tKXCnB-mdYAAECoAACSP0xG1YJoEp0Tdf9RRr_oQEAAwIAA3kAAzYE",
        "AgACAgIAAxkBAAII-mjUB2krb-wpJHrDLTm-JmTAUIOpAAJN_TEbVgmgSvLBILVYqUVvAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAII92jUB2n7cFtiz32bs6DA7oikthXJAAJK_TEbVgmgSgsIDqLvuwhHAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAII9mjUB2l9-ZXKuPAtoYplzUolCjz9AAJJ_TEbVgmgSnbmSdWJ8XbXAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAII-WjUB2lZpTtYtztKEkeN2NC0I3t2AAJM_TEbVgmgSjj5MZ66C2WNAQADAgADeQADNgQ",
        "AgACAgIAAxkBAAII-GjUB2mXeXvNkBdE7BY6tVWiS_i9AAJL_TEbVgmgSgvdk3PGcdxRAQADAgADeQADNgQ",

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await message.bot.send_media_group(
        chat_id=message.chat.id,
        media=media
    )

    # Спрашиваем выбор
    await message.answer(
        "Оберіть порядковий номер крему 🤲:",
        reply_markup=kb.creams_solar
    )

@router.callback_query(F.data == 'cream_1')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_1", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII3mjUBl98Gzo0LkDqcE2IUK3XQ-9GAAIX-TEbUfKhSrj61lNfIdyeAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()


@router.callback_query(F.data == 'cream_2')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_2", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII-mjUB2krb-wpJHrDLTm-JmTAUIOpAAJN_TEbVgmgSvLBILVYqUVvAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()


@router.callback_query(F.data == 'cream_3')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_3", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII92jUB2n7cFtiz32bs6DA7oikthXJAAJK_TEbVgmgSgsIDqLvuwhHAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()

@router.callback_query(F.data == 'cream_4')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_4", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII9mjUB2l9-ZXKuPAtoYplzUolCjz9AAJJ_TEbVgmgSnbmSdWJ8XbXAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()



@router.callback_query(F.data == 'cream_5')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_5", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII-WjUB2lZpTtYtztKEkeN2NC0I3t2AAJM_TEbVgmgSjj5MZ66C2WNAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()


@router.callback_query(F.data == 'cream_6')
async def show_hairstyles(callback: CallbackQuery):
    with open("../Creams/Cream_6", "r", encoding="utf-8") as f:
        price_text = f.read()
    file_ids = [
        "AgACAgIAAxkBAAII-GjUB2mXeXvNkBdE7BY6tVWiS_i9AAJL_TEbVgmgSgvdk3PGcdxRAQADAgADeQADNgQ"

    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]

    # Отправляем альбом
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    await asyncio.sleep(0.65)
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Ще щось з кремів?", reply_markup=kb.creams_solar)
    await callback.answer()