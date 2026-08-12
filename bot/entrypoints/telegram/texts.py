"""All user-facing copy for the Telegram layer. Handlers must never hardcode
strings — they call functions/constants from here so texts.py stays the one
place a copywriter needs to touch. parse_mode is HTML everywhere."""

from __future__ import annotations

import html
from datetime import date, datetime
from zoneinfo import ZoneInfo

from bot.adapters.nabve_client import NabveReply, NabveStatus, PluginSuggestion
from bot.domain.entities import (
    ContactMessage,
    MenuButton,
    MenuGroup,
    Order,
    OrderStatus,
    PasswordEntry,
    Tariff,
    User,
)
from bot.service_layer.order_service import OrderStats
from bot.service_layer.tariff_service import TariffInfo

SEPARATOR = "▬▬▬▬▬▬▬▬▬▬▬▬"

# Played by render.reveal() as a loading flourish before a tariff/individual card.
CARD_REVEAL_STICKER_ID = "CAACAgUAAxkBAAMPanneTekWageC6NonYDF0NAdup4AAAqEAA8iUZBTlOvHR3aRelz0E"

# Shown while a voice message is being transcribed (see voice.py) — replaces
# the "⏳ Распознаю..." text as the waiting indicator.
VOICE_PROCESSING_STICKER_ID = "CAACAgQAAxkBAAM5anow7Vyn2HTiZYzBhBeRYj4ccS8AAqUaAAILS3lRPwABBdxtuJaAPQQ"

# Everything is stored in UTC (bot/domain/entities.py); this is the only
# place it gets converted for display, since this bot's audience is a
# single-timezone (Russian-speaking) admin/user base rather than per-user
# localized.
DISPLAY_TZ = ZoneInfo("Europe/Moscow")


def _local(dt: datetime) -> datetime:
    return dt.astimezone(DISPLAY_TZ)

# ---------------------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------------------

BTN_TARIFFS = "🚀 Тарифы курса"
BTN_INDIVIDUAL = "👤 Индивидуальное занятие"
BTN_FAQ = "❓ Часто задаваемые вопросы"
BTN_CONTACT = "💬 Написать нам"
BTN_ABOUT = "📚 О курсе"
BTN_PASSWORDS = "🔐 Менеджер паролей"
BTN_PASSWORDS_ADD = "➕ Добавить"
BTN_PASSWORDS_LIST = "👀 Посмотреть существующие"
BTN_PASSWORDS_EDIT = "✏️ Редактировать"
BTN_HISTORY = "📜 История переписок"
BTN_BACK_MAIN = "⬅️ Назад"
BTN_BACK_TARIFFS = "⬅️ К тарифам"
BTN_BACK_FAQ = "⬅️ Назад к вопросам"

BTN_SEND_CONTACT = "📱 Отправить контакт"
BTN_SKIP = "⏭ Пропустить"
BTN_CONFIRM_ORDER = "✅ Подтвердить заявку"
BTN_EDIT_ORDER = "✏️ Изменить данные"
BTN_CANCEL_ORDER = "❌ Отменить"
BTN_WAITLIST = "📝 Места закончились — в лист ожидания"

BTN_ADMIN_STATS = "📊 Статистика заявок"
BTN_ADMIN_LIST = "📋 Список новых заявок"
BTN_ADMIN_BROADCAST = "📢 Рассылка"
BTN_ADMIN_SLOTS = "🎟 Управление местами Max"
BTN_ADMIN_APPROVE = "✅ Подтвердить оплату"
BTN_ADMIN_REJECT = "❌ Отклонить заявку"
BTN_ADMIN_EDIT_SLOTS = "✏️ Изменить количество мест"
BTN_ADMIN_BACK = "⬅️ В админ-меню"
BTN_ADMIN_TOOLS = "🆔 Узнать ID"
BTN_ADMIN_MENU_BUILDER = "🧩 Конструктор меню"
BTN_ADMIN_USERS = "👥 Пользователи"
BTN_ADMIN_NABVE = "🤖 NABVE"
BTN_NABVE_STATUS = "📡 Статус"
BTN_NABVE_ASK = "💬 Написать команду"
BTN_NABVE_PLUGINS = "🧩 Ожидающие плагины"
BTN_NABVE_APPROVE = "✅ Одобрить"
BTN_NABVE_REJECT = "❌ Отклонить"
BTN_NABVE_CONFIRM_YES = "✅ Да"
BTN_NABVE_CONFIRM_NO = "❌ Отмена"
BTN_USERS_RECENT = "🕓 Последние в боте"
BTN_USERS_NEW = "🆕 Новые пользователи"
BTN_USERS_FIND = "🔎 Найти по нику/номеру"
BTN_USERS_BANNED = "🚫 Забаненные"
BTN_BAN = "🚫 БАН"
BTN_UNBAN = "✅ Разбан"
BTN_CONFIRM_BAN = "✅ Да, забанить"
BTN_CANCEL_BAN = "❌ Отмена"

BTN_ADD_GROUP = "➕ Добавить группу"
BTN_RENAME_GROUP = "✏️ Переименовать группу"
BTN_DELETE_GROUP = "🗑 Удалить группу"
BTN_ADD_BUTTON = "➕ Добавить кнопку"
BTN_RENAME_BUTTON = "✏️ Переименовать"
BTN_EDIT_CONTENT = "🖊 Изменить содержимое"
BTN_DELETE_BUTTON = "🗑 Удалить кнопку"
BTN_BACK_TO_GROUPS = "⬅️ К группам"
BTN_BACK_TO_GROUP = "⬅️ К группе"
BTN_CONTENT_DONE = "✅ Готово"
BTN_CONTENT_CANCEL = "❌ Отмена"
BTN_CONFIRM_DELETE = "✅ Да, удалить"
BTN_CANCEL_DELETE = "❌ Отмена"


def tariff_button_text(info: TariffInfo) -> str:
    return f"{info.emoji} {info.title} — {info.price_usd}$"


def max_tariff_button_text(info: TariffInfo, remaining: int) -> str:
    return f"{info.emoji} {info.title} — {info.price_usd}$ (осталось мест: {remaining})"


def sign_up_button_text(info: TariffInfo) -> str:
    return f"✅ Записаться на {info.title}"


# ---------------------------------------------------------------------------
# Main menu / about
# ---------------------------------------------------------------------------

WELCOME_TEXT = f"""🎓 <b>Backend Python Developer + AI интенсив</b>

Практический курс, который проведёт вас с нуля до уверенного backend-разработчика на Python — с упором на то, где и как в реальной работе применять нейросети.

{SEPARATOR}

▪️ Python с нуля до продвинутого уровня
▪️ Свой Telegram-бот, FastAPI, PostgreSQL, Docker
▪️ Подготовка к трудоустройству на middle-позицию
▪️ Полные записи всех уроков остаются с вами навсегда

Выберите, что вас интересует 👇"""

HELP_TEXT = "ℹ️ Используйте кнопки меню, чтобы посмотреть тарифы, задать вопрос или связаться с куратором."

# ---------------------------------------------------------------------------
# Voice-message transcription
# ---------------------------------------------------------------------------

VOICE_TRANSCRIBING = "⏳ Распознаю голосовое, подождите немного..."
VOICE_TRANSCRIBE_FAILED = "❌ Не удалось распознать голосовое сообщение."
VOICE_TRANSCRIBE_EMPTY = "🤷 В голосовом сообщении не удалось разобрать речь."
VOICE_SUMMARIZING = "⏳ Делаю краткий пересказ..."
VOICE_SUMMARIZE_FAILED = "❌ Не удалось сделать краткий пересказ."

BTN_VOICE_SUMMARIZE = "📝 Кратко"


def voice_transcript_text(text: str) -> str:
    return f"🎙 <b>Распознанный текст:</b>\n\n{text}"


def voice_summary_text(text: str) -> str:
    return f"📝 <b>Кратко:</b>\n\n{text}"

# Set via Bot API (main.py, set_my_description/set_my_short_description) —
# no BotFather chat needed. Plain text only: Telegram doesn't render HTML/
# Markdown in either of these, unlike the in-chat texts above.
BOT_SHORT_DESCRIPTION = (
    "🎓 Backend Python Developer + AI интенсив — курс с нуля до middle. "
    "Тарифы, вопросы и запись прямо в боте."
)
BOT_DESCRIPTION = """🎓 Backend Python Developer + AI интенсив

Практический курс, который проведёт вас с нуля до уверенного backend-разработчика на Python — с упором на то, где и как в реальной работе применять нейросети.

▪️ Python с нуля до продвинутого уровня
▪️ Свой Telegram-бот, FastAPI, PostgreSQL, Docker
▪️ Подготовка к трудоустройству на middle-позицию
▪️ Полные записи всех уроков остаются с вами навсегда

Нажмите «Старт», чтобы посмотреть тарифы и записаться."""


def my_id_text(telegram_id: int) -> str:
    return f"🆔 Ваш Telegram ID: <code>{telegram_id}</code>"

ABOUT_TEXT = f"""📚 <b>Программа курса по месяцам</b>

{SEPARATOR}

🗓 <b>Месяц 1</b>
▪️ База Python до ООП
▪️ Где применять нейросети, а где писать код самому

🗓 <b>Месяц 2</b>
▪️ Свой Telegram-бот на aiogram
▪️ FastAPI, SQLAlchemy, PostgreSQL
▪️ Git, Docker, Alembic
▪️ Куда двигаться в IT дальше

🗓 <b>Месяц 3</b> <i>(тариф Pro и выше)</i>
▪️ Разбор pet-проекта для трудоустройства
▪️ Полный разбор возможностей ИИ и что изучать дальше
▪️ 2 индивидуальных занятия по вопросам (по договорённости)
▪️ Составление первого резюме

🗓 <b>Месяц 4</b> <i>(тариф Max)</i>
▪️ Мок-собеседование
▪️ Подготовка к реальному интервью на middle-позицию
▪️ Менторство ещё 1 месяц после курса
▪️ 2 индивидуальных занятия с каждым

{SEPARATOR}

🎁 На любом тарифе — полные записи всех уроков и групповой чат для учеников.

Тарифы и цены — в разделе «{BTN_TARIFFS}»."""


def common_benefits_block(free_consultations_remaining: int) -> str:
    return f"""🎁 <b>Это есть в любом тарифе:</b>

▪️ Полные записи всех уроков курса
▪️ Групповой чат для учеников
▪️ Первым 20 ученикам — бесплатная консультация (осталось: {free_consultations_remaining})"""


TARIFFS_LIST_TEXT = f"""🚀 <b>Тарифы курса</b>

Выберите тариф, чтобы посмотреть, что в него входит 👇"""

_MONTH_1_2 = """🗓 <b>Месяц 1</b>
▪️ База Python до ООП
▪️ Где применять нейросети, а где писать код самому

🗓 <b>Месяц 2</b>
▪️ Свой Telegram-бот, FastAPI, SQLAlchemy, PostgreSQL
▪️ Git, Docker, Alembic
▪️ Куда двигаться в IT дальше"""

_MONTH_3 = """🗓 <b>Месяц 3</b>
▪️ Разбор pet-проекта для трудоустройства
▪️ Полный разбор возможностей ИИ и что изучать дальше
▪️ 2 индивидуальных занятия по вопросам (по договорённости)
▪️ Составление первого резюме"""

_MONTH_4 = """🗓 <b>Месяц 4</b>
▪️ Мок-собеседование
▪️ Подготовка к реальному интервью на middle-позицию
▪️ Менторство ещё 1 месяц после курса
▪️ 2 индивидуальных занятия с каждым"""


def tariff_card_text(info: TariffInfo, free_consultations_remaining: int, max_slot_remaining: int | None = None) -> str:
    header = f"{info.emoji} <b>Тариф {info.title}</b>\n\n💰 <b>{info.price_usd}$</b>"

    if info.tariff == Tariff.BASE:
        duration = "⏱ 2 месяца обучения, 3 урока в неделю по 1 часу 20 минут"
        body = _MONTH_1_2
    elif info.tariff == Tariff.PRO:
        duration = "⏱ 3 месяца обучения, 3 урока в неделю по 1 часу 20 минут"
        body = f"{_MONTH_1_2}\n\n{_MONTH_3}"
    elif info.tariff == Tariff.MAX:
        duration = "⏱ 4 месяца обучения + менторство"
        body = f"{_MONTH_1_2}\n\n{_MONTH_3}\n\n{_MONTH_4}"
    else:
        raise ValueError(f"tariff_card_text() is only for paid group tariffs, got {info.tariff}")

    parts = [header, duration, SEPARATOR, body, SEPARATOR, common_benefits_block(free_consultations_remaining)]

    if info.tariff == Tariff.MAX:
        if max_slot_remaining is not None and max_slot_remaining > 0:
            parts.append(f"🔥 <b>Осталось всего {max_slot_remaining} места!</b>")
        else:
            parts.append("😔 Места на Max закончились. Можно оставить заявку в лист ожидания.")

    return "\n\n".join(parts)


def individual_card_text(info: TariffInfo) -> str:
    return f"""{info.emoji} <b>Индивидуальное занятие</b>

💰 <b>{info.price_usd}$</b> / 1 час

Занятие в заранее оговорённое удобное для вас время — разбираем именно ваши вопросы и задачи."""


# ---------------------------------------------------------------------------
# FAQ
# ---------------------------------------------------------------------------

FAQ_ITEMS: list[tuple[str, str, str]] = [
    ("schedule", "Как проходят занятия?", "Занятия проходят онлайн, 3 раза в неделю по 1 часу 20 минут, в удобное для группы время. Все уроки записываются и остаются у вас навсегда."),
    ("experience", "Нужен ли опыт программирования?", "Нет, курс рассчитан на новичков — старт с самых основ Python."),
    ("missed", "Что если я пропущу урок?", "Ничего страшного: запись урока будет доступна сразу после занятия, вы сможете посмотреть её в любое удобное время."),
    ("payment", "Как проходит оплата?", "После оформления заявки с вами свяжется менеджер и пришлёт реквизиты для оплаты. Занятия начинаются после подтверждения оплаты."),
]

FAQ_LIST_TEXT = "❓ <b>Часто задаваемые вопросы</b>\n\nВыберите вопрос 👇"


def faq_answer_text(question: str, answer: str) -> str:
    return f"❓ <b>{question}</b>\n\n{answer}"


# ---------------------------------------------------------------------------
# Contact
# ---------------------------------------------------------------------------


ASK_CONTACT_MESSAGE = "✍️ Напишите ваше сообщение — оно будет отправлено администратору, и мы ответим вам здесь."
CONTACT_INPUT_PLACEHOLDER = "Можете написать администратору прямо отсюда"
BTN_TO_MAIN_MENU = "⬅️ На главную"
INVALID_CONTACT_MESSAGE = "❌ Отправьте сообщение текстом:"
CONTACT_MESSAGE_SENT = "✅ Сообщение отправлено! Скоро вам ответят."
CONTACT_CANCELLED = "👌 Хорошо."

ASK_ADMIN_REPLY = "✍️ Введите ответ — он будет отправлен пользователю от имени бота:"
ADMIN_REPLY_SENT = "✅ Ответ отправлен."
ADMIN_REPLY_FAILED = "❌ Не удалось отправить — пользователь мог заблокировать бота."

CANNOT_BAN_ADMIN = "🚫 Нельзя забанить администратора."

BTN_SEND_TO_CURATOR = "✅ Да, отправить"
BTN_DISMISS = "❌ Нет"

SUGGEST_SEND_TO_CURATOR = "💬 Хотите отправить это сообщение куратору?"


def admin_contact_notification(from_full_name: str, from_username: str | None, telegram_id: int, text: str) -> str:
    username_part = f"@{from_username}" if from_username else "без username — ответить можно только через бота"
    return f"""✉️ <b>Новое сообщение</b>

👤 От: {from_full_name} ({username_part})
🆔 ID: <code>{telegram_id}</code>

{SEPARATOR}

{text}"""


def user_reply_text(text: str) -> str:
    return f"💬 <b>Ответ от куратора:</b>\n\n{text}"


# Stickers can't carry a caption, so a sticker reply is sent as this line
# followed by the sticker itself, instead of user_reply_text()'s single message.
ADMIN_REPLY_PREFIX = "💬 <b>Ответ от куратора:</b>"
STICKER_HISTORY_PLACEHOLDER = "🎨 [стикер]"


# ---------------------------------------------------------------------------
# Order flow
# ---------------------------------------------------------------------------

CONTACT_RECEIVED = "✅ Контакт получен."
ASK_NAME = "✍️ Введите ваше имя:"
ASK_CONTACT = "📞 Отправьте номер телефона кнопкой ниже или напишите Telegram-username, чтобы куратор мог с вами связаться:"
ASK_COMMENT = "💬 Хотите что-то уточнить или добавить? Напишите вопрос — или нажмите «Пропустить»."
ASK_INDIVIDUAL_TIME = "🕐 Когда вам удобно позаниматься? Напишите день и время:"
INVALID_NAME = "❌ Имя не может быть пустым. Введите ваше имя:"
INVALID_CONTACT = "❌ Отправьте контакт кнопкой или напишите номер телефона/username текстом:"
INVALID_TIME = "❌ Напишите, пожалуйста, день и время текстом:"


def order_confirmation_text(order: Order, info: TariffInfo) -> str:
    comment = order.comment or "—"
    return f"""📋 <b>Проверьте заявку перед отправкой</b>

{SEPARATOR}

{info.emoji} Тариф: <b>{info.title}</b>
👤 Имя: {order.name}
📞 Контакт: {order.contact}
💬 Комментарий: {comment}

{SEPARATOR}

Всё верно?"""


PAYMENT_STUB_MESSAGE = """✅ <b>Заявка принята!</b>

Реквизиты для оплаты пришлёт менеджер лично — с вами свяжутся в течение 24 часов."""

WAITLIST_MESSAGE = """📝 <b>Вы в листе ожидания на тариф Max</b>

Все места сейчас заняты. Как только освободится место, куратор свяжется с вами первым."""

ORDER_CANCELLED_TEXT = "❌ Заявка отменена."

CUSTOMER_PAYMENT_CONFIRMED = "🎉 <b>Оплата подтверждена!</b>\n\nДобро пожаловать на курс — куратор свяжется с вами с дальнейшими инструкциями."
CUSTOMER_ORDER_REJECTED = "😔 К сожалению, ваша заявка была отклонена. Если это ошибка — напишите куратору."


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

ADMIN_MENU_TEXT = "🛠 <b>Админ-панель</b>\n\nВыберите раздел 👇"
ADMIN_ACCESS_DENIED = "⛔ У вас нет доступа к этой команде."
ADMIN_BROADCAST_PROMPT = "📢 Введите текст рассылки. Он будет отправлен всем пользователям бота."
ADMIN_SLOTS_PROMPT = "✏️ Введите новое общее количество мест на Max (целым числом):"
ADMIN_SLOTS_INVALID = "❌ Введите целое неотрицательное число:"

NABVE_MENU_TEXT = "🤖 <b>NABVE</b>\n\nЛичный ассистент на домашнем ПК. Выберите действие 👇"
ASK_NABVE_PROMPT = "💬 Напишите, что должен сделать NABVE (как в обычном текстовом чате с ассистентом):"
NABVE_NOT_CONFIGURED = (
    "⚠️ NABVE_BASE_URL/NABVE_API_TOKEN не заданы в .env — раздел недоступен."
)
NABVE_NO_PENDING_PLUGINS = "Пока нет плагинов, ожидающих одобрения."
NABVE_PLUGIN_APPROVED = "✅ Плагин одобрен и включён на стороне NABVE1."
NABVE_PLUGIN_REJECTED = "❌ Плагин отклонён и удалён."


def admin_new_order_notification(order: Order, info: TariffInfo) -> str:
    comment = order.comment or "—"
    status_note = "\n\n🕒 <i>Лист ожидания — мест сейчас нет</i>" if order.status == OrderStatus.WAITLIST else ""
    return f"""🆕 <b>Новая заявка #{order.id}</b>

{info.emoji} Тариф: <b>{info.title} ({info.price_usd}$)</b>
👤 Имя: {order.name}
📞 Контакт: {order.contact}
💬 Комментарий: {comment}
🆔 Telegram ID: <code>{order.telegram_id}</code>{status_note}"""


def admin_order_approved_note(order_id: int) -> str:
    return f"✅ Заявка #{order_id} — оплата подтверждена."


def admin_order_rejected_note(order_id: int) -> str:
    return f"❌ Заявка #{order_id} — отклонена."


def admin_stats_text(stats: OrderStats, tariff_infos: dict[Tariff, TariffInfo]) -> str:
    lines = [f"{tariff_infos[tariff].emoji} {tariff_infos[tariff].title}: {count}" for tariff, count in stats.by_tariff.items()]
    return f"""📊 <b>Статистика заявок</b>

{SEPARATOR}

{chr(10).join(lines)}

{SEPARATOR}

Всего заявок: <b>{stats.total}</b>
✅ Подтверждено: <b>{stats.confirmed}</b>
📈 Конверсия: <b>{stats.conversion:.0%}</b>"""


def admin_orders_list_text(orders: list[Order], tariff_infos: dict[Tariff, TariffInfo], page: int, total_pages: int) -> str:
    if not orders:
        return "📋 Новых заявок нет."

    lines = []
    for order in orders:
        info = tariff_infos[order.tariff]
        lines.append(f"#{order.id} {info.emoji} {info.title} — {order.name}, {order.contact}")

    return f"📋 <b>Новые заявки</b> (стр. {page + 1}/{total_pages})\n\n" + "\n".join(lines)


def admin_slots_status_text(total: int, taken: int, remaining: int) -> str:
    return f"""🎟 <b>Управление местами Max</b>

Сейчас: занято {taken} из {total} (осталось {remaining})"""


def admin_slots_updated_text(total: int) -> str:
    return f"✅ Готово. Новое количество мест на Max: {total}."


def admin_broadcast_result_text(sent: int, total: int) -> str:
    return f"✅ Рассылка завершена. Отправлено: {sent} из {total}."


# ---------------------------------------------------------------------------
# Admin: users (metrics, recent/new lists, lookup by username/phone)
# ---------------------------------------------------------------------------

ADMIN_USERS_MENU_TEXT = "👥 <b>Пользователи</b>\n\nВыберите раздел 👇"
ASK_USER_QUERY = "🔎 Введите @username или номер телефона:"
USER_NOT_FOUND = "❌ Не найден — либо такого пользователя нет, либо он не делился username/номером."
NO_USERS_YET = "Пока никто не заходил в бота."


def _user_line(user: User) -> str:
    label = f"@{user.username}" if user.username else user.full_name
    phone_part = f" — 📞 {user.phone}" if user.phone else ""
    return f"▪️ {label} — <code>{user.telegram_id}</code>{phone_part}"


def admin_recent_users_text(users: list[User]) -> str:
    if not users:
        return f"🕓 <b>Последние в боте</b>\n\n{NO_USERS_YET}"
    lines = [f"{_user_line(user)} — {_local(user.last_seen_at):%d.%m %H:%M}" for user in users]
    return "🕓 <b>Последние в боте</b>\n\n" + "\n".join(lines)


def admin_new_users_text(users: list[User]) -> str:
    if not users:
        return f"🆕 <b>Новые пользователи</b>\n\n{NO_USERS_YET}"
    lines = [f"{_user_line(user)} — {_local(user.registered_at):%d.%m %H:%M}" for user in users]
    return "🆕 <b>Новые пользователи</b>\n\n" + "\n".join(lines)


def find_user_result_text(user: User) -> str:
    username_part = f"@{user.username}" if user.username else "без username"
    phone_part = user.phone or "не делился номером"
    status_line = "\n🚫 Статус: <b>забанен</b>" if user.is_banned else ""
    return f"""✅ <b>Найден</b>

👤 Имя: {user.full_name}
🔤 Username: {username_part}
📞 Телефон: {phone_part}
🆔 Telegram ID: <code>{user.telegram_id}</code>
🕓 Последний раз в боте: {_local(user.last_seen_at):%d.%m.%Y %H:%M}
📅 Зарегистрирован: {_local(user.registered_at):%d.%m.%Y %H:%M}{status_line}"""


NO_BANNED_USERS = "Забаненных нет."


def admin_banned_users_text(users: list[User]) -> str:
    if not users:
        return f"🚫 <b>Забаненные</b>\n\n{NO_BANNED_USERS}"
    return "🚫 <b>Забаненные</b>\n\nНажмите на пользователя, чтобы разбанить:"


def user_banned_toast(name: str) -> str:
    return f"🚫 {name} забанен(а)."


def user_unbanned_toast(name: str) -> str:
    return f"✅ {name} разбанен(а)."


# Shown to a banned user instead of any normal response (see
# middlewares.TouchUserMiddleware) — the first message they get after being
# banned, then BANNED_REPEAT_TEXT for every update after that.
BANNED_FIRST_TEXT = "🚫 Ты забанен ЛОЛ 😂"
BANNED_REPEAT_TEXT = "💰 5000$ = Разбан"


# ---------------------------------------------------------------------------
# Admin tools: get file_id for sticker/photo/video
# ---------------------------------------------------------------------------

ADMIN_TOOLS_PROMPT = """🆔 <b>Узнать ID файла</b>

Отправьте стикер, фото или видео — пришлю его file_id.
Можно отправлять сколько угодно подряд."""


def admin_tools_sticker_id(file_id: str) -> str:
    return f"🆔 ID стикера:\n<code>{file_id}</code>"


def admin_tools_photo_id(file_id: str) -> str:
    return f"🆔 ID фото:\n<code>{file_id}</code>"


def admin_tools_video_id(file_id: str) -> str:
    return f"🆔 ID видео:\n<code>{file_id}</code>"


# ---------------------------------------------------------------------------
# Menu builder (admin constructor for main-menu groups/buttons)
# ---------------------------------------------------------------------------

MENU_BUILDER_GROUPS_TEXT = "🧩 <b>Конструктор меню</b>\n\nГруппы кнопок, которые видят пользователи в главном меню:"
ASK_GROUP_TITLE = "✍️ Введите название группы:"
ASK_GROUP_RENAME = "✍️ Введите новое название группы:"
ASK_BUTTON_TITLE = "✍️ Введите текст кнопки:"
ASK_BUTTON_RENAME = "✍️ Введите новый текст кнопки:"
ASK_BUTTON_CONTENT = """📝 Отправьте содержимое кнопки — можно несколько сообщений подряд: текст (со ссылками), фото, видео, стикер.

Когда закончите — нажмите «✅ Готово»."""
CONTENT_ITEM_ADDED = "✅ Добавлено ({count})."
GROUP_NOT_FOUND = "❌ Группа не найдена — возможно, её уже удалили."
BUTTON_NOT_FOUND = "❌ Кнопка не найдена — возможно, её уже удалили."
NO_GROUPS_YET = "Пока нет ни одной группы."
NO_BUTTONS_YET = "В этой группе пока нет кнопок."


def menu_group_screen_text(group: MenuGroup, buttons: list[MenuButton]) -> str:
    if not buttons:
        body = NO_BUTTONS_YET
    else:
        body = "\n".join(f"▪️ {button.title}" for button in buttons)
    return f"""📁 <b>{group.title}</b>

{body}"""


def menu_button_screen_text(button: MenuButton, content_items_count: int) -> str:
    return f"""🔘 <b>{button.title}</b>

Элементов содержимого: {content_items_count}"""


def confirm_delete_group_text(group: MenuGroup) -> str:
    return f"Удалить группу «<b>{group.title}</b>» вместе со всеми её кнопками и содержимым?"


def confirm_delete_button_text(button: MenuButton) -> str:
    return f"Удалить кнопку «<b>{button.title}</b>»?"


# ---------------------------------------------------------------------------
# Public: browsing admin-built groups/buttons
# ---------------------------------------------------------------------------


def custom_group_text(group: MenuGroup) -> str:
    return f"📁 <b>{group.title}</b>\n\nВыберите пункт 👇"


CUSTOM_GROUP_EMPTY = "Пока здесь пусто — загляните позже."


# ---------------------------------------------------------------------------
# Message history ("История переписок")
# ---------------------------------------------------------------------------

BTN_HISTORY_EARLIER = "◀️ За день раньше"
NO_MESSAGES_THIS_DAY = "Сообщений за этот день нет."
NO_EARLIER_MESSAGES = "Это самые старые сообщения."


def history_day_text(day: date, messages: list[ContactMessage]) -> str:
    header = f"📜 <b>История переписок — {day:%d.%m.%Y}</b>"
    if not messages:
        return f"{header}\n\n{NO_MESSAGES_THIS_DAY}"
    lines = [
        f"{'🧑‍💼 Куратор' if m.from_admin else '🙋 Вы'} · {_local(m.created_at):%H:%M}\n{m.text}"
        for m in messages
    ]
    return f"{header}\n\n" + "\n\n".join(lines)


# ---------------------------------------------------------------------------
# NABVE (remote-control bridge to a personal NABVE1 assistant)
# ---------------------------------------------------------------------------


def nabve_status_text(status: NabveStatus) -> str:
    detail_line = f"\n{status.detail}" if status.detail else ""
    return f"📡 <b>Статус NABVE1</b>\n\nСостояние: <b>{status.state}</b>{detail_line}"


def nabve_reply_text(reply: NabveReply) -> str:
    return reply.text


def nabve_unreachable_text(error: str) -> str:
    return f"⚠️ Не удалось связаться с NABVE1.\n\n<code>{html.escape(error)}</code>"


def nabve_plugin_list_text(suggestions: list[PluginSuggestion]) -> str:
    if not suggestions:
        return f"🧩 <b>Ожидающие плагины</b>\n\n{NABVE_NO_PENDING_PLUGINS}"
    lines = [
        f"• <b>{s.plugin_name or 'без имени'}</b> — {s.description}"
        + (" ⚠️" if s.requires_manual_review else "")
        for s in suggestions
    ]
    return "🧩 <b>Ожидающие плагины</b>\n\n" + "\n".join(lines)


def nabve_plugin_card_text(suggestion: PluginSuggestion) -> str:
    review_note = (
        "\n\n⚠️ Сработали проверки безопасности при генерации — посмотрите код внимательно."
        if suggestion.requires_manual_review
        else ""
    )
    flags = f"\nФлаги: {', '.join(suggestion.safety_flags)}" if suggestion.safety_flags else ""
    return (
        f"🧩 <b>{suggestion.plugin_name or 'без имени'}</b>\n\n"
        f"{suggestion.description}{flags}{review_note}"
    )


def nabve_plugin_code_text(code: str) -> str:
    return f"<pre>{html.escape(code)}</pre>"


# ---------------------------------------------------------------------------
# Password manager
# ---------------------------------------------------------------------------

ASK_NEW_MASTER_PASSWORD = (
    "🔐 У вас ещё нет хранилища паролей. Придумайте мастер-пароль — он будет "
    "нужен каждый раз, чтобы открыть менеджер паролей. Никому его не сообщайте, "
    "восстановить забытый мастер-пароль будет невозможно."
)
MASTER_PASSWORD_TOO_SHORT = "❌ Слишком короткий. Введите мастер-пароль длиннее (минимум 6 символов):"
ASK_MASTER_PASSWORD = "🔐 Введите мастер-пароль:"
MASTER_PASSWORD_WRONG = "❌ Неверный мастер-пароль. Попробуйте ещё раз:"
PASSWORD_MANAGER_MENU_TEXT = "🔐 <b>Менеджер паролей</b>\n\nВыберите действие 👇"
ASK_ENTRY_TITLE = "✏️ Введите название (например: «GitHub», «Почта»):"
ASK_ENTRY_TITLE_INVALID = "❌ Название не может быть пустым. Введите название:"
ASK_ENTRY_SEED = (
    "🔑 Введите что угодно (например «собака») — это просто чтобы начать, "
    "сам пароль будет сгенерирован случайно и надёжно."
)
NO_SAVED_PASSWORDS = "Пока нет сохранённых паролей."
ENTRY_NOT_FOUND = "❌ Запись не найдена."


def entry_saved_text(title: str, password: str) -> str:
    return (
        f"✅ Сохранено: <b>{title}</b>\n\n"
        f"Пароль: <code>{html.escape(password)}</code>\n\n"
        f"Это единственный раз, когда пароль показан целиком при сохранении — "
        f"дальше его можно посмотреть через «{BTN_PASSWORDS_LIST}»."
    )


def entry_updated_text(title: str, password: str) -> str:
    return (
        f"✅ Обновлено: <b>{title}</b>\n\n"
        f"Новый пароль: <code>{html.escape(password)}</code>"
    )


def password_entry_list_text(entries: list[PasswordEntry]) -> str:
    if not entries:
        return f"👀 <b>Сохранённые пароли</b>\n\n{NO_SAVED_PASSWORDS}"
    return "👀 <b>Сохранённые пароли</b>\n\nВыберите запись 👇"


def password_entry_card_text(entry: PasswordEntry, password: str) -> str:
    return f"🔑 <b>{entry.title}</b>\n\nПароль: <code>{html.escape(password)}</code>"
