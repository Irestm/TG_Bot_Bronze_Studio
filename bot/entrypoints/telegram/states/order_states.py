from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    """Shared flow for every tariff (Base/Pro/Max/Individual).

    For Tariff.INDIVIDUAL, `waiting_for_comment` is repurposed by the handler
    to ask "when are you free?" and is made required instead of skippable —
    see bot/entrypoints/telegram/order.py.
    """

    waiting_for_name = State()
    waiting_for_contact = State()
    waiting_for_comment = State()
    confirmation = State()
