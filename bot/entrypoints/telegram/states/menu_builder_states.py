from aiogram.fsm.state import State, StatesGroup


class MenuBuilderStates(StatesGroup):
    waiting_for_group_title = State()
    waiting_for_group_rename = State()
    waiting_for_button_title = State()
    waiting_for_button_rename = State()
    waiting_for_button_content = State()


class MediaIdStates(StatesGroup):
    listening = State()
