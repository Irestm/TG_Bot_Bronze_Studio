from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

import Bronze.keyboards as kb

router = Router()
ADMIN_ID = "YOUR_ADMIN_ID"


class RegisterHair(StatesGroup):
    name = State()
    number = State()


@router.message(F.text == "Записатись 📌")
async def register_message(message: Message, state: FSMContext):
    await state.set_state(RegisterHair.name)
    await message.answer("Введіть ваше ім’я 🙂:")


@router.message(RegisterHair.name)
async def register_service(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(RegisterHair.number)
    await message.answer(
        "Відправте ваш номер телефону😽:",
        reply_markup=kb.contact
    )

@router.message(RegisterHair.number, F.contact)
async def register_number(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    await state.update_data(number=phone)

    data = await state.get_data()

    await message.bot.send_message(
        ADMIN_ID,
        f"📩 Новий запис на СТРИЖКУ!\n"
        f"👤 Ім’я: {data['name']}\n"
        f"📞 Телефон: {data['number']}"
    )

    await message.answer(
        "✅ Дякуємо! Ми зв’яжемось з вами найближчим часом.",
        reply_markup=kb.services
    )
    await state.clear()