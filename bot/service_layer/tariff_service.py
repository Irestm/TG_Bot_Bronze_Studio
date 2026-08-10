from __future__ import annotations

from dataclasses import dataclass

from bot.domain.entities import SlotType, Tariff, TariffSlot
from bot.service_layer.unit_of_work import UnitOfWorkFactory

# Seed values for the capacity counters. Changed at runtime via the admin
# panel (see AdjustMaxSlotsUseCase) — these only apply the first time a
# counter is read and no row exists for it yet.
DEFAULT_MAX_TARIFF_SEATS = 3
DEFAULT_FREE_CONSULTATIONS = 20


@dataclass(frozen=True)
class TariffInfo:
    tariff: Tariff
    title: str
    price_usd: int
    emoji: str


TARIFFS: dict[Tariff, TariffInfo] = {
    Tariff.BASE: TariffInfo(Tariff.BASE, "Base", 250, "🟢"),
    Tariff.PRO: TariffInfo(Tariff.PRO, "Pro", 300, "🔵"),
    Tariff.MAX: TariffInfo(Tariff.MAX, "Max", 400, "🟣"),
    Tariff.INDIVIDUAL: TariffInfo(Tariff.INDIVIDUAL, "Individual", 25, "⚪️"),
}


class TariffService:
    """Static tariff catalog data plus the live capacity counters (Max seats,
    free consultations) that the sales flow needs to render."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    @staticmethod
    def get_info(tariff: Tariff) -> TariffInfo:
        return TARIFFS[tariff]

    @staticmethod
    def list_paid_tariffs() -> list[TariffInfo]:
        return [TARIFFS[Tariff.BASE], TARIFFS[Tariff.PRO], TARIFFS[Tariff.MAX]]

    async def get_max_tariff_slot(self) -> TariffSlot:
        return await self._get_or_seed_slot(SlotType.MAX_TARIFF, DEFAULT_MAX_TARIFF_SEATS)

    async def get_free_consultation_slot(self) -> TariffSlot:
        return await self._get_or_seed_slot(SlotType.FREE_CONSULTATION, DEFAULT_FREE_CONSULTATIONS)

    async def set_max_tariff_total(self, total: int) -> TariffSlot:
        """Admin action: manually change how many Max seats exist in total."""
        async with self._uow_factory() as uow:
            slot = await uow.tariff_slots.get(SlotType.MAX_TARIFF)
            if slot is None:
                slot = TariffSlot(slot_type=SlotType.MAX_TARIFF, total=total, taken=0)
                await uow.tariff_slots.add(slot)
            else:
                slot.total = total
            await uow.commit()
            return slot

    async def _get_or_seed_slot(self, slot_type: SlotType, default_total: int) -> TariffSlot:
        async with self._uow_factory() as uow:
            slot = await uow.tariff_slots.get(slot_type)
            if slot is None:
                slot = TariffSlot(slot_type=slot_type, total=default_total, taken=0)
                await uow.tariff_slots.add(slot)
                await uow.commit()
            return slot
