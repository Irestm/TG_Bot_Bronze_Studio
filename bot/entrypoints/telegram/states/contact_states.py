from aiogram.fsm.state import State, StatesGroup


class ContactStates(StatesGroup):
    waiting_for_message = State()


class AdminReplyStates(StatesGroup):
    waiting_for_reply = State()
