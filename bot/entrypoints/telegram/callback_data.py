from aiogram.filters.callback_data import CallbackData


class MenuCallback(CallbackData, prefix="menu"):
    """Navigation between static screens. action: tariffs | individual | faq | contact | about | passwords | main"""

    action: str


class VoiceCallback(CallbackData, prefix="voice"):
    """action: summarize — button on a voice transcript message."""

    action: str


class TariffCallback(CallbackData, prefix="tariff"):
    """Opens a specific tariff card. tariff: Tariff.value"""

    tariff: str


class OrderCallback(CallbackData, prefix="order"):
    """Drives the order FSM. action: start | skip_comment | confirm | edit | cancel"""

    action: str
    tariff: str = ""


class FaqCallback(CallbackData, prefix="faq"):
    """action: open | back. question_id empty when action == back."""

    action: str
    question_id: str = ""


class AdminMenuCallback(CallbackData, prefix="adm_menu"):
    """action: stats | list | broadcast | slots | tools | menu_builder | users | nabve | back"""

    action: str


class AdminUsersCallback(CallbackData, prefix="adm_users"):
    """action: recent | new | find | banned"""

    action: str


class AdminOrderCallback(CallbackData, prefix="adm_order"):
    """action: approve | reject"""

    action: str
    order_id: int


class AdminListCallback(CallbackData, prefix="adm_list"):
    """Pagination over the new-orders list."""

    page: int


class AdminSlotsCallback(CallbackData, prefix="adm_slots"):
    """action: edit"""

    action: str


class MenuGroupCallback(CallbackData, prefix="mg"):
    """Admin CRUD for menu groups (the constructor).

    action: list | open | add | rename | delete | confirm_delete
    """

    action: str
    group_id: int = 0


class MenuButtonCallback(CallbackData, prefix="mb"):
    """Admin CRUD for buttons inside a group, and their content.

    action: open | add | rename | edit_content | delete | confirm_delete
          | done_content | cancel_content
    """

    action: str
    group_id: int = 0
    button_id: int = 0


class CustomMenuCallback(CallbackData, prefix="cm"):
    """Public-facing: regular users browsing admin-built groups/buttons.

    action: open_group | open_button
    """

    action: str
    group_id: int = 0
    button_id: int = 0


class ContactReplyCallback(CallbackData, prefix="contact_reply"):
    """Admin taps this on an incoming "write to us" notification to start
    replying to that specific user through the bot."""

    user_id: int


class FallbackContactCallback(CallbackData, prefix="fb_contact"):
    """"Send this to the curator?" prompt shown when a user types plain text
    outside any flow. action: send | dismiss"""

    action: str


class AdminBanCallback(CallbackData, prefix="adm_ban"):
    """action: ban | confirm_ban | cancel | unban

    context decides how the handler redraws itself afterward:
    "notify" (the incoming-message notification — swap its keyboard, keep the
    message text so the admin can still see what was written), "list" (the
    "🚫 Забаненные" screen — re-render the list), "profile" (the found-user
    screen from 🔎 Найти — re-render that user's card).
    """

    action: str
    user_id: int
    context: str = "notify"


class NabveMenuCallback(CallbackData, prefix="nabve_menu"):
    """action: status | ask | plugins | back"""

    action: str


class NabvePluginCallback(CallbackData, prefix="nabve_plugin"):
    """action: show_code | approve | reject"""

    action: str
    suggestion_id: int


class NabveConfirmCallback(CallbackData, prefix="nabve_confirm"):
    """Answers a NABVE1 "confirmation_required" reply from ask(). approved
    is a plain 0/1 int, not bool — aiogram's CallbackData packs fields into
    a short "prefix:field1:field2" string, and a stray ":" or non-primitive
    type there breaks the round trip."""

    token: str
    approved: int


class PasswordManagerCallback(CallbackData, prefix="pwd_menu"):
    """action: add | list | menu | back.

    "menu" re-shows the unlocked add/list/back screen (one level up from
    the entry list or an add/edit confirmation); "back" leaves the password
    manager entirely, back to the bot's main menu — see
    bot/entrypoints/telegram/password_manager.py, which also clears the
    unlocked vault key from FSM data on that one specifically."""

    action: str


class PasswordEntryCallback(CallbackData, prefix="pwd_entry"):
    """action: show | edit"""

    action: str
    entry_id: int


class HistoryCallback(CallbackData, prefix="history"):
    """Paging through a user's own "history переписок". action: earlier.
    day is an ISO date (YYYY-MM-DD) — the day currently on screen, so
    "earlier" knows what to look before."""

    action: str
    day: str
    context: str = "notify"
