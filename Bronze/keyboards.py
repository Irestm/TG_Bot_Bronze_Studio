from aiogram.types import ReplyKeyboardMarkup,KeyboardButton,InlineKeyboardMarkup, InlineKeyboardButton


services = ReplyKeyboardMarkup(
    keyboard = [
        [KeyboardButton(text = "Стрижка✂️"),KeyboardButton(text = "Солярій 😎")],
        [KeyboardButton(text = "Креми🧴"),KeyboardButton(text = "Нігті 💅")],
        [KeyboardButton(text = "Записатись 💌"),KeyboardButton(text = "Новини та Вигода❗")]
    ],
    resize_keyboard = True,
    input_field_placeholder='Чекаєм вашого рішення'
)



services_2 = ReplyKeyboardMarkup(
    keyboard = [
        [KeyboardButton(text = "На першу клавіатуру 1️⃣"),KeyboardButton(text = "Наш сайт🌐")],
        [KeyboardButton(text = "Де припаркуватись🏎️:"),KeyboardButton(text = "Записатись 💌")],
        [KeyboardButton(text = "Контанти📞 та Розташування📍"),KeyboardButton(text = "Новини 📰")]
    ],
    resize_keyboard = True,
    input_field_placeholder='Чекаєм вашого рішення'
)


hair = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Зачіски 👩🏻‍🦱', callback_data='hairstyles'),
            InlineKeyboardButton(text='Кератин & Біозавивка 👩🏼‍🦱', callback_data='keratin_bio-perm')
        ],
        [
            InlineKeyboardButton(text='Ламінування 👱🏻‍♀️', callback_data='lamination'),
            InlineKeyboardButton(text='Чоловічі стрижки 🧔🏼', callback_data='men_haircuts')
        ],
        [
            InlineKeyboardButton(text='Жіночі стрижки 💇‍♀️', callback_data='women_haircuts'),
            InlineKeyboardButton(text='Фарбування 👩‍🎨', callback_data='dyeing')
        ]
    ]
)



key_remove = ReplyKeyboardMarkup(
keyboard = [
        [KeyboardButton(text = "На головну🔙")]
    ],
    resize_keyboard = True,
    input_field_placeholder='Чекаєм вашого рішення'
)



hair_handler = ReplyKeyboardMarkup(
    keyboard = [
        [KeyboardButton(text = "Записатись 📌"),KeyboardButton(text = "На головну🔙")],
        [KeyboardButton(text = "Консультація по цінам 💎")]
    ],
    resize_keyboard = True,
    input_field_placeholder='Чекаєм вашого рішення'
)



record_selection= InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Записатись 🥳', callback_data='registration')
        ],
        [
            InlineKeyboardButton(text='Приклади 🌐', callback_data='example_hair'),
            InlineKeyboardButton(text='На головну 🔙', callback_data='exit')

        ]
    ]
)

contact = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📞 Поділитися контактом", request_contact=True),
            KeyboardButton(text = "На головну🔙")]],
    resize_keyboard=True
)


location_communication= InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Відкрити мапу 🗺️', callback_data='map'),
            InlineKeyboardButton(text='На головну 🔙', callback_data='exit')
        ]
    ]
)

manicure_service = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Записатись 🥳', callback_data='registration'),
            InlineKeyboardButton(text='Прайс 💸', callback_data='manicure_price')
        ],
        [
            InlineKeyboardButton(text='На головну 🔙', callback_data='exit'),
            InlineKeyboardButton(text='Приклади 📸', callback_data='example_manicure')
        ]
    ]
)

solarium_key = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Записатись 🥳', callback_data='registration_solarium'),
            InlineKeyboardButton(text='Калькулятор вартості 🧮', callback_data='calculator_price')
        ],
        [
            InlineKeyboardButton(text='На головну 🔙', callback_data='exit'),
            InlineKeyboardButton(text='Наше обладнання👾', callback_data='equipment')
        ],
[
            InlineKeyboardButton(text='Абонименти ❤️‍🔥', callback_data='season_ticket')
        ]
    ]
)


creams_solar = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text='Крем 1️⃣', callback_data='cream_1'),
            InlineKeyboardButton(text='Крем 2️⃣', callback_data='cream_2')

        ],
        [
            InlineKeyboardButton(text='Крем 3️⃣', callback_data='cream_3'),
            InlineKeyboardButton(text='Крем 4️⃣', callback_data='cream_4')
        ],
        [
            InlineKeyboardButton(text='Крем 5️⃣', callback_data='cream_5'),
            InlineKeyboardButton(text='Крем 6️⃣', callback_data='cream_6')
        ],
        [
            InlineKeyboardButton(text='На головну 🔙', callback_data='exit'),
        ]
    ]
)
