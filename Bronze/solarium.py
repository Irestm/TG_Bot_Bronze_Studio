from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove,InputMediaPhoto
from aiogram import Router, F
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

import Bronze.keyboards as kb

router = Router()


class Calc(StatesGroup):
    minute = State()


@router.message(F.text == "Солярій 😎")
async def registration(message: Message):
    await message.answer_sticker(
        "CAACAgIAAxkBAAP9aM6L9jxJ38diaA2dZJ2uj4oBH8IAAnQCAAIggRUAAWi4Xu4-tv27NgQ",
        reply_markup=ReplyKeyboardRemove()
    )
    await message.answer("Оберіть що бажаєте 🌞: ", reply_markup=kb.solarium_key)

@router.callback_query(F.data== "calculator_price")
async def calculate(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Calc.minute)
    await callback.message.answer("Введіть кількість хвилин в солярії ⏱")
    await callback.answer()

@router.message(Calc.minute)
async def get_minutes(message: Message, state: FSMContext):
  try:
    minutes = message.text
    await message.answer(f"{minutes} хвилин будуть коштувати: {int(minutes)*16} грн 🌞")
    await message.answer("Що бажаєте далі? 😏", reply_markup=kb.record_selection)
    await state.clear()
  except ValueError:
      await message.answer("❌ Введіть будь ласка тільки цифрами 🤗:")





@router.callback_query(F.data == 'season_ticket')
async def show_women_haircuts(callback: CallbackQuery):
    with open("../Text_price/Season_Ticket", "r", encoding="utf-8") as f:
        price_text = f.read()
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Що бажаєте далі? 😏", reply_markup=kb.record_selection)
    await callback.answer()



@router.callback_query(F.data == 'equipment')
async def send_multiple_photos(callback: CallbackQuery):
    file_ids = [
        "AgACAgIAAxkBAAIFhmjOlRiAAAGJJQPsidNdKuR_lgitpQACevsxG3t3eEpwGP5WCOl8fgEAAwIAA3gAAzYE"
    ]

    media = [InputMediaPhoto(media=f_id) for f_id in file_ids]
    await callback.message.bot.send_media_group(
        chat_id=callback.message.chat.id,
        media=media
    )
    with open("../Text_price/New_Lamp", "r", encoding="utf-8") as f:
        price_text = f.read()
    await callback.message.answer(price_text, parse_mode="HTML")
    await callback.message.answer("Що бажаєте далі? 😏", reply_markup=kb.record_selection)
    await callback.answer()