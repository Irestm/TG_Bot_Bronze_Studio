from __future__ import annotations

from dataclasses import dataclass

from bot.domain.entities import Order, OrderStatus, SlotType, Tariff
from bot.service_layer.unit_of_work import UnitOfWorkFactory


UNPROCESSED_STATUSES = (OrderStatus.NEW, OrderStatus.WAITLIST, OrderStatus.PENDING_MANUAL_PAYMENT)


@dataclass(frozen=True)
class CreateOrderCommand:
    telegram_id: int
    tariff: Tariff
    name: str
    contact: str
    comment: str | None = None


@dataclass(frozen=True)
class OrderStats:
    total: int
    by_tariff: dict[Tariff, int]
    confirmed: int

    @property
    def conversion(self) -> float:
        return (self.confirmed / self.total) if self.total else 0.0


class OrderService:
    """Creates and progresses orders (leads) through their lifecycle.

    Every method opens its own UoW, exactly like the RegisterUserUseCase this
    project already had — one unit of work per business operation.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def create_order(self, command: CreateOrderCommand) -> Order:
        async with self._uow_factory() as uow:
            order = Order(
                telegram_id=command.telegram_id,
                tariff=command.tariff,
                name=command.name,
                contact=command.contact,
                comment=command.comment,
            )

            if command.tariff == Tariff.MAX:
                slot = await uow.tariff_slots.get(SlotType.MAX_TARIFF)
                if slot is not None and slot.is_available:
                    slot.take()
                else:
                    order.status = OrderStatus.WAITLIST

            await uow.orders.add(order)
            await uow.commit()
            return order

    async def get_order(self, order_id: int) -> Order | None:
        async with self._uow_factory() as uow:
            return await uow.orders.get(order_id)

    async def list_orders(self, status: OrderStatus | None = None) -> list[Order]:
        async with self._uow_factory() as uow:
            if status is None:
                return await uow.orders.list_all()
            return await uow.orders.list_by_status(status)

    async def list_unprocessed(self) -> list[Order]:
        """Orders that haven't been confirmed or rejected by an admin yet."""
        orders = await self.list_orders()
        return [order for order in orders if order.status in UNPROCESSED_STATUSES]

    async def confirm_payment(self, order_id: int) -> Order:
        async with self._uow_factory() as uow:
            order = await uow.orders.get(order_id)
            if order is None:
                raise ValueError(f"Order {order_id} not found")
            order.status = OrderStatus.CONFIRMED
            await uow.commit()
            return order

    async def reject_order(self, order_id: int) -> Order:
        async with self._uow_factory() as uow:
            order = await uow.orders.get(order_id)
            if order is None:
                raise ValueError(f"Order {order_id} not found")

            if order.tariff == Tariff.MAX and order.status not in (OrderStatus.WAITLIST, OrderStatus.REJECTED):
                slot = await uow.tariff_slots.get(SlotType.MAX_TARIFF)
                if slot is not None:
                    slot.release()

            order.status = OrderStatus.REJECTED
            await uow.commit()
            return order

    async def get_stats(self) -> OrderStats:
        async with self._uow_factory() as uow:
            orders = await uow.orders.list_all()
            by_tariff: dict[Tariff, int] = {tariff: 0 for tariff in Tariff}
            confirmed = 0
            for order in orders:
                by_tariff[order.tariff] += 1
                if order.status == OrderStatus.CONFIRMED:
                    confirmed += 1
            return OrderStats(total=len(orders), by_tariff=by_tariff, confirmed=confirmed)
