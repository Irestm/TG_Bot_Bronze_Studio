from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

import Bronze.keyboards as kb

router = Router()
ADMIN_ID = "YOUR_ADMIN_ID"


class Register(StatesGroup):
    name = State()
    number = State()


@router.callback_query(F.data == 'registration')
async def register(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Register.name)
    await callback.message.answer("Введіть ваше ім’я 🙂:")
    await callback.answer()



@router.message(F.text == "Записатись 💌")
async def register_message(message: Message, state: FSMContext):
    await message.answer("Введіть ваше ім’я 🙂:")
    await state.set_state(Register.name)




@router.message(Register.name)
async def register_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Register.number)
    await message.answer("Відправте ваш номер телефону😽:", reply_markup=kb.contact)


@router.message(Register.number, F.contact)
async def register_number(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    await state.update_data(number=phone)

    data = await state.get_data()

    # Отправка админу
    await message.bot.send_message(
        ADMIN_ID,
        f"📩 Новий запис!\n"
        f"👤 Ім’я: {data['name']}\n"
        f"📞 Телефон: {data['number']}"
    )

    await message.answer(
        "✅ Дякуємо! Ми зв’яжемось з вами найближчим часом.",
        reply_markup=kb.services
    )
    await state.clear()
