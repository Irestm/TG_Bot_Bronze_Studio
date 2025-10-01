import json
from aiogram import Router, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

router = Router()

ADMINS = [1104815311]
FILE = "text.json"


class TextState(StatesGroup):
    new = State()


def load_text() -> str:
    """Загрузить текст из файла"""
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("text", "")
    except FileNotFoundError:
        return ""


def save_text(text: str):
    """Сохранить текст в файл, перезаписывая старый"""
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump({"text": text}, f, ensure_ascii=False, indent=2)


@router.message(F.text == "/push")
async def start_edit(msg: types.Message, state: FSMContext):
    """Админ начинает ввод нового текста"""
    if msg.from_user.id not in ADMINS:
        await msg.answer("⛔ У вас неає доступу")
        return
    await state.set_state(TextState.new)
    await msg.answer("✍️ Введить новий текст:")


@router.message(TextState.new)
async def save_new(msg: types.Message, state: FSMContext):
    """Сохранение нового текста"""
    save_text(msg.text)
    await state.clear()
    await msg.answer("✅ Текст оновлено.")


@router.message(F.text == "Новини 📰")
async def send_text(msg: types.Message):
    """Отправка текста пользователю при нажатии кнопки"""
    text = load_text()
    await msg.answer(text if text else "Текст ещё не задан.")
