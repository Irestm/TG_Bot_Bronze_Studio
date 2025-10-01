from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.filters import Command, CommandStart
from aiogram import Router, F
import Bronze.keyboards as kb

router = Router()
ADMIN_ID = "YOUR_ADMIN_ID"

user_data = {}




@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer('Вітаємо, яка послуга вас цікавить 😀?', reply_markup=kb.services)

@router.message(Command('help'))
async def cmd_help(message: Message):
    await message.answer('Оновлення клавіатури зроблено 🩶', reply_markup=kb.services)


@router.message(F.text == "Стрижка✂️")
async def haircut_menu(message: Message):
    await message.answer_sticker(
        "CAACAgIAAxkBAAPYaMAfxwpHoNFlqELPuTPwdvhnuHMAAt4MAAKUeSBKmP6hkx5f4642BA",
        reply_markup=kb.hair_handler
    )
    await message.answer("Наші категорії стрижок 😊: ", reply_markup=kb.hair)

# ✅ Inline callbacks для стрижек
@router.callback_query(F.data == 'hairstyles')
async def show_hairstyles(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

@router.callback_query(F.data == 'keratin_bio-perm')
async def show_keratin(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

@router.callback_query(F.data == 'lamination')
async def show_lamination(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

@router.callback_query(F.data == 'men_haircuts')
async def show_men_haircuts(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

@router.callback_query(F.data == 'women_haircuts')
async def show_women_haircuts(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

@router.callback_query(F.data == 'dyeing')
async def show_dyeing(callback: CallbackQuery):
    await callback.message.answer("Записатись можна нижще 😏", reply_markup=kb.hair_handler)
    await callback.answer()

# Примеры и запись
@router.callback_query(F.data == 'example_hair')
async def example_hair(callback: CallbackQuery):
    await callback.message.answer('Наш інстаграм 🤩: https://www.instagram.com/bronze.studio_/',reply_markup=kb.key_remove)
    await callback.answer()


@router.message(F.text == "На головну🔙")
async def plus_funktion(message: Message):
    await message.answer_sticker(
        "CAACAgIAAxkBAAIBA2jRqYV1C-AzYgWPs4xSz30dLPmdAAKdBwACRvusBPwonQK1DFRGNgQ")
    await message.answer("З поверненням 😉\nЧекаємо на ваш вибір:",
        reply_markup = kb.services)


@router.message(F.text == "Консультація по цінам 💎")
async def contact_location(message: Message):
    await message.answer_sticker("CAACAgEAAxkBAAIBCWjZeTpWSfc-7q5FAxJulsMyS2WWAAK9AgACECRZRFi07YhMio_aNgQ",
                                 reply_markup=ReplyKeyboardRemove())

    await message.answer("📍 Адреса: вул. Левка Лук'яненка, 29"
                         "\n📞 Телефон: +380-96-650-65-04"
                         "\n🕒 Режим роботи: щодня з 10:00 до 20:00", reply_markup=kb.location_communication)
# На головну
@router.callback_query(F.data == 'exit')
async def exit_button(callback: CallbackQuery):
    try:
        await callback.message.delete()
    except:
        pass
    await callback.message.answer("Оберіть що бажаєте 🤗 :", reply_markup=kb.services)
