"""Inline keyboard builders. One function per screen — handlers only call
these, they never construct a keyboard inline (pun intended).

The one exception is the phone-contact step: Telegram's `request_contact`
button only exists on the reply keyboard, not on inline keyboards, so that
single step uses a small ReplyKeyboardMarkup. Every other screen in this bot
is pure inline, as requested.
"""

from __future__ import annotations

from datetime import date

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.adapters.nabve_client import PluginSuggestion
from bot.domain.entities import MenuButton, MenuGroup, Order, PasswordEntry, Tariff, User
from bot.entrypoints.telegram import texts
from bot.entrypoints.telegram.callback_data import (
    AdminBanCallback,
    AdminListCallback,
    AdminMenuCallback,
    AdminOrderCallback,
    AdminSlotsCallback,
    AdminUsersCallback,
    ContactReplyCallback,
    CustomMenuCallback,
    FaqCallback,
    FallbackContactCallback,
    HistoryCallback,
    MenuCallback,
    MenuButtonCallback,
    MenuGroupCallback,
    NabveConfirmCallback,
    NabveMenuCallback,
    NabvePluginCallback,
    OrderCallback,
    PasswordEntryCallback,
    PasswordManagerCallback,
    TariffCallback,
    VoiceCallback,
)
from bot.service_layer.tariff_service import TariffInfo

# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------


def main_menu_keyboard(groups: list[MenuGroup] | None = None, show_history: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_TARIFFS, callback_data=MenuCallback(action="tariffs"))
    builder.button(text=texts.BTN_INDIVIDUAL, callback_data=MenuCallback(action="individual"))
    builder.button(text=texts.BTN_FAQ, callback_data=MenuCallback(action="faq"))
    builder.button(text=texts.BTN_CONTACT, callback_data=MenuCallback(action="contact"))
    builder.button(text=texts.BTN_ABOUT, callback_data=MenuCallback(action="about"))
    builder.button(text=texts.BTN_PASSWORDS, callback_data=MenuCallback(action="passwords"))
    if show_history:
        builder.button(text=texts.BTN_HISTORY, callback_data=MenuCallback(action="history"))
    for group in groups or []:
        builder.button(text=group.title, callback_data=CustomMenuCallback(action="open_group", group_id=group.id))
    builder.adjust(1)
    return builder.as_markup()


def back_to_main_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    return builder.as_markup()


def voice_transcript_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_VOICE_SUMMARIZE, callback_data=VoiceCallback(action="summarize"))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Tariffs
# ---------------------------------------------------------------------------


def tariffs_list_keyboard(paid_tariffs: list[TariffInfo], max_remaining: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for info in paid_tariffs:
        if info.tariff == Tariff.MAX:
            label = texts.max_tariff_button_text(info, max_remaining)
        else:
            label = texts.tariff_button_text(info)
        builder.button(text=label, callback_data=TariffCallback(tariff=info.tariff.value))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


def tariff_card_keyboard(info: TariffInfo, slots_available: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if info.tariff == Tariff.MAX and not slots_available:
        builder.button(text=texts.BTN_WAITLIST, callback_data=OrderCallback(action="start", tariff=info.tariff.value))
    else:
        builder.button(
            text=texts.sign_up_button_text(info),
            callback_data=OrderCallback(action="start", tariff=info.tariff.value),
        )
    builder.button(text=texts.BTN_BACK_TARIFFS, callback_data=MenuCallback(action="tariffs"))
    builder.adjust(1)
    return builder.as_markup()


def individual_keyboard(info: TariffInfo) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.sign_up_button_text(info),
        callback_data=OrderCallback(action="start", tariff=info.tariff.value),
    )
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Order FSM
# ---------------------------------------------------------------------------


def request_contact_keyboard() -> ReplyKeyboardMarkup:
    """The one reply keyboard used mid-flow — request_contact requires it."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=texts.BTN_SEND_CONTACT, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def contact_input_keyboard() -> ReplyKeyboardMarkup:
    """A reply keyboard purely to set `input_field_placeholder` — inline
    keyboards can't carry one. One real button (back to main) rather than an
    empty keyboard, so it's still obviously navigable."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=texts.BTN_TO_MAIN_MENU)]],
        resize_keyboard=True,
        input_field_placeholder=texts.CONTACT_INPUT_PLACEHOLDER,
    )


def skip_comment_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_SKIP, callback_data=OrderCallback(action="skip_comment"))
    return builder.as_markup()


def order_confirmation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_CONFIRM_ORDER, callback_data=OrderCallback(action="confirm"))
    builder.button(text=texts.BTN_EDIT_ORDER, callback_data=OrderCallback(action="edit"))
    builder.button(text=texts.BTN_CANCEL_ORDER, callback_data=OrderCallback(action="cancel"))
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# FAQ
# ---------------------------------------------------------------------------


def faq_list_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for question_id, question, _answer in texts.FAQ_ITEMS:
        builder.button(text=question, callback_data=FaqCallback(action="open", question_id=question_id))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


def faq_answer_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_BACK_FAQ, callback_data=FaqCallback(action="back"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


def admin_menu_keyboard(nabve_enabled: bool = False) -> InlineKeyboardMarkup:
    """nabve_enabled controls whether the "🤖 NABVE" button even appears —
    when NABVE_BASE_URL/NABVE_API_TOKEN aren't set (see
    bot/bootstrap.py::UseCases.nabve_client), entrypoints/telegram/nabve.py's
    router isn't registered at all (see main.py), so showing the button
    anyway would be a dead tap with no handler behind it."""
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_ADMIN_STATS, callback_data=AdminMenuCallback(action="stats"))
    builder.button(text=texts.BTN_ADMIN_LIST, callback_data=AdminMenuCallback(action="list"))
    builder.button(text=texts.BTN_ADMIN_BROADCAST, callback_data=AdminMenuCallback(action="broadcast"))
    builder.button(text=texts.BTN_ADMIN_SLOTS, callback_data=AdminMenuCallback(action="slots"))
    builder.button(text=texts.BTN_ADMIN_TOOLS, callback_data=AdminMenuCallback(action="tools"))
    builder.button(text=texts.BTN_ADMIN_MENU_BUILDER, callback_data=AdminMenuCallback(action="menu_builder"))
    builder.button(text=texts.BTN_ADMIN_USERS, callback_data=AdminMenuCallback(action="users"))
    if nabve_enabled:
        builder.button(text=texts.BTN_ADMIN_NABVE, callback_data=AdminMenuCallback(action="nabve"))
    builder.adjust(1)
    return builder.as_markup()


def admin_back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    return builder.as_markup()


def admin_order_notification_keyboard(order: Order) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.BTN_ADMIN_APPROVE,
        callback_data=AdminOrderCallback(action="approve", order_id=order.id),
    )
    builder.button(
        text=texts.BTN_ADMIN_REJECT,
        callback_data=AdminOrderCallback(action="reject", order_id=order.id),
    )
    builder.adjust(1)
    return builder.as_markup()


def admin_orders_list_keyboard(page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=AdminListCallback(page=page - 1).pack()))
    if page + 1 < total_pages:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=AdminListCallback(page=page + 1).pack()))
    if nav_row:
        builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back").pack()))
    return builder.as_markup()


def admin_slots_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_ADMIN_EDIT_SLOTS, callback_data=AdminSlotsCallback(action="edit"))
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    builder.adjust(1)
    return builder.as_markup()


def admin_tools_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    return builder.as_markup()


def admin_users_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_USERS_RECENT, callback_data=AdminUsersCallback(action="recent"))
    builder.button(text=texts.BTN_USERS_NEW, callback_data=AdminUsersCallback(action="new"))
    builder.button(text=texts.BTN_USERS_FIND, callback_data=AdminUsersCallback(action="find"))
    builder.button(text=texts.BTN_USERS_BANNED, callback_data=AdminUsersCallback(action="banned"))
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    builder.adjust(1)
    return builder.as_markup()


def admin_banned_users_keyboard(users: list[User]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for user in users:
        label = f"🔓 @{user.username}" if user.username else f"🔓 {user.full_name}"
        builder.button(
            text=label, callback_data=AdminBanCallback(action="unban", user_id=user.telegram_id, context="list")
        )
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=AdminMenuCallback(action="users"))
    builder.adjust(1)
    return builder.as_markup()


def admin_users_back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=AdminMenuCallback(action="users"))
    return builder.as_markup()


def contact_reply_keyboard(user_id: int, admin_ids: list[int]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Ответить", callback_data=ContactReplyCallback(user_id=user_id))
    if user_id not in admin_ids:
        builder.button(text=texts.BTN_BAN, callback_data=AdminBanCallback(action="ban", user_id=user_id, context="notify"))
    builder.adjust(1)
    return builder.as_markup()


def contact_unban_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Shown on a notification message right after banning that user, so an
    accidental tap is one more tap away from undone."""
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Ответить", callback_data=ContactReplyCallback(user_id=user_id))
    builder.button(text=texts.BTN_UNBAN, callback_data=AdminBanCallback(action="unban", user_id=user_id, context="notify"))
    builder.adjust(1)
    return builder.as_markup()


def confirm_ban_keyboard(user_id: int, context: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.BTN_CONFIRM_BAN, callback_data=AdminBanCallback(action="confirm_ban", user_id=user_id, context=context)
    )
    builder.button(
        text=texts.BTN_CANCEL_BAN, callback_data=AdminBanCallback(action="cancel", user_id=user_id, context=context)
    )
    builder.adjust(1)
    return builder.as_markup()


def found_user_keyboard(user: User, admin_ids: list[int]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if user.telegram_id not in admin_ids:
        if user.is_banned:
            builder.button(
                text=texts.BTN_UNBAN, callback_data=AdminBanCallback(action="unban", user_id=user.telegram_id, context="profile")
            )
        else:
            builder.button(
                text=texts.BTN_BAN, callback_data=AdminBanCallback(action="ban", user_id=user.telegram_id, context="profile")
            )
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=AdminMenuCallback(action="users"))
    builder.adjust(1)
    return builder.as_markup()


def suggest_send_to_curator_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_SEND_TO_CURATOR, callback_data=FallbackContactCallback(action="send"))
    builder.button(text=texts.BTN_DISMISS, callback_data=FallbackContactCallback(action="dismiss"))
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Menu builder (admin constructor)
# ---------------------------------------------------------------------------


def menu_groups_keyboard(groups: list[MenuGroup]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for group in groups:
        builder.button(text=f"📁 {group.title}", callback_data=MenuGroupCallback(action="open", group_id=group.id))
    builder.button(text=texts.BTN_ADD_GROUP, callback_data=MenuGroupCallback(action="add"))
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    builder.adjust(1)
    return builder.as_markup()


def menu_group_screen_keyboard(group: MenuGroup, buttons: list[MenuButton]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for button in buttons:
        builder.button(
            text=f"🔘 {button.title}",
            callback_data=MenuButtonCallback(action="open", group_id=group.id, button_id=button.id),
        )
    builder.button(text=texts.BTN_ADD_BUTTON, callback_data=MenuButtonCallback(action="add", group_id=group.id))
    builder.button(text=texts.BTN_RENAME_GROUP, callback_data=MenuGroupCallback(action="rename", group_id=group.id))
    builder.button(text=texts.BTN_DELETE_GROUP, callback_data=MenuGroupCallback(action="delete", group_id=group.id))
    builder.button(text=texts.BTN_BACK_TO_GROUPS, callback_data=MenuGroupCallback(action="list"))
    builder.adjust(1)
    return builder.as_markup()


def confirm_delete_group_keyboard(group_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_CONFIRM_DELETE, callback_data=MenuGroupCallback(action="confirm_delete", group_id=group_id))
    builder.button(text=texts.BTN_CANCEL_DELETE, callback_data=MenuGroupCallback(action="open", group_id=group_id))
    builder.adjust(1)
    return builder.as_markup()


def menu_button_screen_keyboard(group_id: int, button_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_RENAME_BUTTON, callback_data=MenuButtonCallback(action="rename", group_id=group_id, button_id=button_id))
    builder.button(text=texts.BTN_EDIT_CONTENT, callback_data=MenuButtonCallback(action="edit_content", group_id=group_id, button_id=button_id))
    builder.button(text=texts.BTN_DELETE_BUTTON, callback_data=MenuButtonCallback(action="delete", group_id=group_id, button_id=button_id))
    builder.button(text=texts.BTN_BACK_TO_GROUP, callback_data=MenuGroupCallback(action="open", group_id=group_id))
    builder.adjust(1)
    return builder.as_markup()


def confirm_delete_button_keyboard(group_id: int, button_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.BTN_CONFIRM_DELETE,
        callback_data=MenuButtonCallback(action="confirm_delete", group_id=group_id, button_id=button_id),
    )
    builder.button(
        text=texts.BTN_CANCEL_DELETE,
        callback_data=MenuButtonCallback(action="open", group_id=group_id, button_id=button_id),
    )
    builder.adjust(1)
    return builder.as_markup()


def content_collection_keyboard(group_id: int, button_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_CONTENT_DONE, callback_data=MenuButtonCallback(action="done_content", group_id=group_id, button_id=button_id))
    builder.button(text=texts.BTN_CONTENT_CANCEL, callback_data=MenuButtonCallback(action="cancel_content", group_id=group_id, button_id=button_id))
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Public: browsing admin-built groups/buttons
# ---------------------------------------------------------------------------


def custom_group_keyboard(group_id: int, buttons: list[MenuButton]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for button in buttons:
        builder.button(text=button.title, callback_data=CustomMenuCallback(action="open_button", group_id=group_id, button_id=button.id))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


def back_to_custom_group_keyboard(group_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=CustomMenuCallback(action="open_group", group_id=group_id))
    return builder.as_markup()


def history_keyboard(day: date, has_earlier: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_earlier:
        builder.button(text=texts.BTN_HISTORY_EARLIER, callback_data=HistoryCallback(action="earlier", day=day.isoformat()))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=MenuCallback(action="main"))
    builder.adjust(1)
    return builder.as_markup()


# -- NABVE (remote-control bridge to a personal NABVE1 assistant) ----------


def nabve_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_NABVE_STATUS, callback_data=NabveMenuCallback(action="status"))
    builder.button(text=texts.BTN_NABVE_ASK, callback_data=NabveMenuCallback(action="ask"))
    builder.button(text=texts.BTN_NABVE_PLUGINS, callback_data=NabveMenuCallback(action="plugins"))
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="back"))
    builder.adjust(1)
    return builder.as_markup()


def nabve_back_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=AdminMenuCallback(action="nabve"))
    return builder.as_markup()


def nabve_plugin_list_keyboard(suggestions: list[PluginSuggestion]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for suggestion in suggestions:
        label = suggestion.plugin_name or suggestion.description[:40]
        builder.button(
            text=f"🧩 {label}", callback_data=NabvePluginCallback(action="show_code", suggestion_id=suggestion.id)
        )
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=AdminMenuCallback(action="nabve"))
    builder.adjust(1)
    return builder.as_markup()


def nabve_plugin_card_keyboard(suggestion_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.BTN_NABVE_APPROVE, callback_data=NabvePluginCallback(action="approve", suggestion_id=suggestion_id)
    )
    builder.button(
        text=texts.BTN_NABVE_REJECT, callback_data=NabvePluginCallback(action="reject", suggestion_id=suggestion_id)
    )
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=NabveMenuCallback(action="plugins"))
    builder.adjust(1)
    return builder.as_markup()


def nabve_confirm_keyboard(token: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_NABVE_CONFIRM_YES, callback_data=NabveConfirmCallback(token=token, approved=1))
    builder.button(text=texts.BTN_NABVE_CONFIRM_NO, callback_data=NabveConfirmCallback(token=token, approved=0))
    builder.adjust(1)
    return builder.as_markup()


# -- Password manager --------------------------------------------------


def password_manager_unlocked_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_PASSWORDS_ADD, callback_data=PasswordManagerCallback(action="add"))
    builder.button(text=texts.BTN_PASSWORDS_LIST, callback_data=PasswordManagerCallback(action="list"))
    builder.button(text=texts.BTN_BACK_MAIN, callback_data=PasswordManagerCallback(action="back"))
    builder.adjust(1)
    return builder.as_markup()


def password_manager_back_keyboard() -> InlineKeyboardMarkup:
    """"Back" after an add/edit confirmation — one level up, to the
    unlocked add/list/back menu, not all the way out to the bot's main
    menu (that's password_manager_unlocked_keyboard's own "back")."""
    builder = InlineKeyboardBuilder()
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=PasswordManagerCallback(action="menu"))
    return builder.as_markup()


def password_entry_list_keyboard(entries: list[PasswordEntry]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for entry in entries:
        builder.button(
            text=f"🔑 {entry.title}", callback_data=PasswordEntryCallback(action="show", entry_id=entry.id)
        )
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=PasswordManagerCallback(action="menu"))
    builder.adjust(1)
    return builder.as_markup()


def password_entry_card_keyboard(entry_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=texts.BTN_PASSWORDS_EDIT, callback_data=PasswordEntryCallback(action="edit", entry_id=entry_id)
    )
    builder.button(text=texts.BTN_ADMIN_BACK, callback_data=PasswordManagerCallback(action="list"))
    builder.adjust(1)
    return builder.as_markup()
