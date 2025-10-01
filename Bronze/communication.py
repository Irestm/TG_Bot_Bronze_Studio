import asyncio
from aiogram.types import Message,ReplyKeyboardRemove, CallbackQuery
from aiogram.filters import CommandStart
from aiogram import Router,F



import Bronze.keyboards as kb


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer('Вітаємо, яка послуга вас цікавить 😀?', reply_markup=kb.services)

@router.message(F.text == "Контанти📞 та Розташування📍")
async def contact_location(message: Message):
    await message.answer_sticker("CAACAgIAAxkBAAPaaMGu1zJkQJT2s2bIfBB15eM2k2kAAlwEAAI_lcwKUaH58IUzugE2BA",
                                 reply_markup=ReplyKeyboardRemove())

    await message.answer("📍 Адреса: вул. Левка Лук'яненка, 29"
                         "\n🚇 Метро: Мінська (5 хвилин пішки)"
                         "\n📞 Телефон: +380-96-650-65-04"
                         "\n🕒 Режим роботи: щодня з 10:00 до 20:00", reply_markup=kb.location_communication)

@router.callback_query(F.data == 'map')
async def instagram(callback: CallbackQuery):
    await callback.message.answer('https://bit.ly/41LF7yi')
    await callback.answer()
    await asyncio.sleep(3)
    await callback.message.answer_sticker("CAACAgIAAxkBAAPeaMG728SeYSPoZbqUny1ntkrjOM4AAjMWAAKPoQABSJ7XdoAZbJhDNgQ")
    await callback.message.answer("Ще щось бажаєте?", reply_markup=kb.services)



