from aiogram.fsm.state import State, StatesGroup


class BroadcastStates(StatesGroup):
    waiting_for_message = State()


class SlotsStates(StatesGroup):
    waiting_for_new_total = State()


class FindUserStates(StatesGroup):
    waiting_for_query = State()
