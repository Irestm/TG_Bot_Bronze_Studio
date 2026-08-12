import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.bootstrap import UseCases
from bot.entrypoints.telegram import keyboards, texts
from bot.entrypoints.telegram.callback_data import MenuCallback, PasswordEntryCallback, PasswordManagerCallback
from bot.entrypoints.telegram.render import render, try_delete
from bot.entrypoints.telegram.states.password_manager_states import PasswordManagerStates

router = Router(name="password_manager")

logger = logging.getLogger(__name__)

_MIN_MASTER_PASSWORD_LENGTH = 6


def _encode_key(key: bytes) -> str:
    # PasswordManagerService._derive_key already returns urlsafe-base64
    # bytes (Fernet's own key format) — plain ASCII, safe to store as a str
    # in FSM data without a second encoding step.
    return key.decode("ascii")


def _decode_key(key_str: str) -> bytes:
    return key_str.encode("ascii")


def register_handlers(router: Router, use_cases: UseCases) -> None:
    """No admin_ids filter here, unlike admin.py/nabve.py — the password
    manager is available to every user of the bot, gated by their own
    per-user master password (see
    bot/service_layer/password_manager_service.py), not by Telegram user id.

    The derived encryption key lives only in FSMContext data
    (`vault_key`, base64-text) for the duration of one unlocked session —
    never persisted (see PasswordManagerService's own docstring) — and is
    dropped whenever the user leaves back to the bot's main menu. Every
    fresh entry into /passwords re-asks the master password; there's no
    "stay unlocked."""
    service = use_cases.password_manager_service

    async def _enter(telegram_id: int, send, state: FSMContext) -> None:
        await state.clear()
        if await service.has_vault(telegram_id):
            await state.set_state(PasswordManagerStates.waiting_for_master_password)
            await send(texts.ASK_MASTER_PASSWORD)
        else:
            await state.set_state(PasswordManagerStates.waiting_for_new_master_password)
            await send(texts.ASK_NEW_MASTER_PASSWORD)

    async def _get_vault_key(state: FSMContext) -> bytes | None:
        data = await state.get_data()
        key_str = data.get("vault_key")
        return _decode_key(key_str) if key_str else None

    async def _show_unlocked_menu(send, state: FSMContext) -> None:
        await state.set_state(None)  # clears the input-mode marker, keeps vault_key in data
        await send(
            texts.PASSWORD_MANAGER_MENU_TEXT,
            reply_markup=keyboards.password_manager_unlocked_keyboard(),
            parse_mode="HTML",
        )

    # -- Entry point ---------------------------------------------------------

    @router.message(Command("passwords"))
    async def cmd_passwords(message: Message, state: FSMContext) -> None:
        await _enter(message.from_user.id, message.answer, state)

    @router.callback_query(MenuCallback.filter(F.action == "passwords"))
    async def open_passwords(callback: CallbackQuery, state: FSMContext) -> None:
        await _enter(callback.from_user.id, callback.message.answer, state)
        await callback.answer()

    @router.message(PasswordManagerStates.waiting_for_new_master_password)
    async def process_new_master_password(message: Message, state: FSMContext) -> None:
        master_password = (message.text or "").strip()
        await try_delete(message)  # the master password itself must not linger in chat history
        if len(master_password) < _MIN_MASTER_PASSWORD_LENGTH:
            await message.answer(texts.MASTER_PASSWORD_TOO_SHORT)
            return

        key = await service.create_vault(message.from_user.id, master_password)
        await state.update_data(vault_key=_encode_key(key))
        await _show_unlocked_menu(message.answer, state)

    @router.message(PasswordManagerStates.waiting_for_master_password)
    async def process_master_password(message: Message, state: FSMContext) -> None:
        master_password = (message.text or "").strip()
        await try_delete(message)
        key = await service.unlock(message.from_user.id, master_password)
        if key is None:
            await message.answer(texts.MASTER_PASSWORD_WRONG)
            return

        await state.update_data(vault_key=_encode_key(key))
        await _show_unlocked_menu(message.answer, state)

    # -- Navigation ------------------------------------------------------

    @router.callback_query(PasswordManagerCallback.filter(F.action == "menu"))
    async def back_to_unlocked_menu(callback: CallbackQuery, state: FSMContext) -> None:
        if await _get_vault_key(state) is None:
            await _enter(callback.from_user.id, callback.message.answer, state)
            await callback.answer()
            return
        await state.set_state(None)
        await render(callback, texts.PASSWORD_MANAGER_MENU_TEXT, keyboards.password_manager_unlocked_keyboard())
        await callback.answer()

    @router.callback_query(PasswordManagerCallback.filter(F.action == "back"))
    async def leave_password_manager(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()  # drops vault_key — a fresh master-password prompt next time
        groups = await use_cases.menu_service.list_groups()
        show_history = await use_cases.history_service.has_history(callback.from_user.id)
        await render(callback, texts.WELCOME_TEXT, keyboards.main_menu_keyboard(groups, show_history))
        await callback.answer()

    # -- Add / edit entry -----------------------------------------------

    @router.callback_query(PasswordManagerCallback.filter(F.action == "add"))
    async def start_add_entry(callback: CallbackQuery, state: FSMContext) -> None:
        if await _get_vault_key(state) is None:
            await _enter(callback.from_user.id, callback.message.answer, state)
            await callback.answer()
            return
        await state.update_data(editing_entry_id=None)
        await state.set_state(PasswordManagerStates.waiting_for_title)
        await callback.message.answer(texts.ASK_ENTRY_TITLE)
        await callback.answer()

    @router.callback_query(PasswordEntryCallback.filter(F.action == "edit"))
    async def start_edit_entry(
        callback: CallbackQuery, callback_data: PasswordEntryCallback, state: FSMContext
    ) -> None:
        if await _get_vault_key(state) is None:
            await _enter(callback.from_user.id, callback.message.answer, state)
            await callback.answer()
            return
        await state.update_data(editing_entry_id=callback_data.entry_id)
        await state.set_state(PasswordManagerStates.waiting_for_title)
        await callback.message.answer(texts.ASK_ENTRY_TITLE)
        await callback.answer()

    @router.message(PasswordManagerStates.waiting_for_title)
    async def process_entry_title(message: Message, state: FSMContext) -> None:
        title = (message.text or "").strip()
        if not title:
            await message.answer(texts.ASK_ENTRY_TITLE_INVALID)
            return
        await state.update_data(title=title)
        await state.set_state(PasswordManagerStates.waiting_for_seed)
        await message.answer(texts.ASK_ENTRY_SEED)

    @router.message(PasswordManagerStates.waiting_for_seed)
    async def process_entry_seed(message: Message, state: FSMContext) -> None:
        # The word itself is never read past this point (see
        # PasswordManagerService._generate_strong_password) — it's only a
        # UX trigger, so no validation on its content, and it's deleted
        # right along with the master password for the same chat-hygiene
        # reason.
        await try_delete(message)

        key = await _get_vault_key(state)
        data = await state.get_data()
        title = data.get("title")
        editing_entry_id = data.get("editing_entry_id")
        await state.update_data(editing_entry_id=None, title=None)
        await state.set_state(None)

        if key is None or not title:
            await _enter(message.from_user.id, message.answer, state)
            return

        if editing_entry_id:
            result = await service.update_entry(message.from_user.id, key, editing_entry_id, title)
            if result is None:
                await message.answer(texts.ENTRY_NOT_FOUND, reply_markup=keyboards.password_manager_back_keyboard())
                return
            entry, generated_password = result
            await message.answer(
                texts.entry_updated_text(entry.title, generated_password),
                reply_markup=keyboards.password_manager_back_keyboard(),
                parse_mode="HTML",
            )
        else:
            entry, generated_password = await service.add_entry(message.from_user.id, key, title)
            await message.answer(
                texts.entry_saved_text(entry.title, generated_password),
                reply_markup=keyboards.password_manager_back_keyboard(),
                parse_mode="HTML",
            )

    # -- View existing -----------------------------------------------------

    @router.callback_query(PasswordManagerCallback.filter(F.action == "list"))
    async def show_entry_list(callback: CallbackQuery, state: FSMContext) -> None:
        key = await _get_vault_key(state)
        if key is None:
            await _enter(callback.from_user.id, callback.message.answer, state)
            await callback.answer()
            return
        entries = await service.list_entries(callback.from_user.id)
        await render(
            callback, texts.password_entry_list_text(entries), keyboards.password_entry_list_keyboard(entries)
        )
        await callback.answer()

    @router.callback_query(PasswordEntryCallback.filter(F.action == "show"))
    async def show_entry_card(
        callback: CallbackQuery, callback_data: PasswordEntryCallback, state: FSMContext
    ) -> None:
        key = await _get_vault_key(state)
        if key is None:
            await _enter(callback.from_user.id, callback.message.answer, state)
            await callback.answer()
            return
        entry = await service.get_entry(callback.from_user.id, callback_data.entry_id)
        if entry is None:
            await callback.answer(texts.ENTRY_NOT_FOUND, show_alert=True)
            return
        password = service.reveal(key, entry)
        await render(
            callback,
            texts.password_entry_card_text(entry, password),
            keyboards.password_entry_card_keyboard(entry.id),
        )
        await callback.answer()
