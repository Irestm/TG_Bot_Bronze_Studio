from aiogram.fsm.state import State, StatesGroup


class AskNabveStates(StatesGroup):
    waiting_for_text = State()
