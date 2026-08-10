from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bot.domain.entities import SlotType


class SlotsExhausted(Exception):
    """Raised when trying to take a slot from a counter that has none left."""

    def __init__(self, slot_type: SlotType) -> None:
        super().__init__(f"No slots left for {slot_type}")
        self.slot_type = slot_type
