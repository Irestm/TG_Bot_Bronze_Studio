from aiogram.fsm.state import State, StatesGroup


class PasswordManagerStates(StatesGroup):
    waiting_for_new_master_password = State()
    waiting_for_master_password = State()
    waiting_for_title = State()
    waiting_for_seed = State()
