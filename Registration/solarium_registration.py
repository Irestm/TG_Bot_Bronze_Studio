from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

import Bronze.keyboards as kb

router = Router()
ADMIN_ID = "YOUR_ADMIN_ID"


class RegisterSolar(StatesGroup):
    name = State()
    service_2 = State()
    number = State()


@router.callback_query(F.data == 'registration_solarium')
async def register(callback: CallbackQuery, state: FSMContext):
    await state.set_state(RegisterSolar.name)
    await callback.message.answer("Введіть ваше ім’я 🙂:",reply_markup = kb.key_remove)
    await callback.answer()


@router.message(RegisterSolar.name)
async def register_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(RegisterSolar.service_2)
    await message.answer("Скільки хвилин 🕰️:")


@router.message(RegisterSolar.service_2)
async def register_service(message: Message, state: FSMContext):
    await state.update_data(service_2=message.text)
    await state.set_state(RegisterSolar.number)
    await message.answer(
        "Відправте ваш номер телефону😽:",
        reply_markup=kb.contact
    )


@router.message(RegisterSolar.number, F.contact)
async def register_number(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    await state.update_data(number=phone)

    data = await state.get_data()

    await message.bot.send_message(
        ADMIN_ID,
        f"📩 Новий запис в СОЛЯРІЙ!\n"
        f"👤 Ім’я: {data['name']}\n"
        f"⌛ Хвилин: {data['service_2']}\n"
        f"📞 Телефон: {data['number']}"
    )

    await message.answer(
        "✅ Дякуємо! Ми зв’яжемось з вами найближчим часом.",
        reply_markup=kb.services
    )
    await state.clear()
