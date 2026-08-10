from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from bot.domain.entities import OrderStatus
from bot.service_layer.unit_of_work import UnitOfWorkFactory


@dataclass(frozen=True)
class PaymentStub:
    order_id: int
    status: OrderStatus


class PaymentServiceInterface(ABC):
    """The seam future payment providers plug into.

    Handlers/services only ever depend on this interface, never on
    `PaymentService` directly — swapping in a real gateway later is a
    bootstrap.py change, same as swapping the UoW backend.
    """

    @abstractmethod
    async def create_payment_stub(self, order_id: int) -> PaymentStub: ...


class PaymentService(PaymentServiceInterface):
    """Manual-payment placeholder: no gateway, no webhook, no card data.

    Marks the order as awaiting manual payment; an admin confirms receipt by
    hand via the "✅ Подтвердить оплату" button on the admin notification,
    which calls OrderService.confirm_payment — that button is standing in for
    a payment webhook until a real gateway exists.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def create_payment_stub(self, order_id: int) -> PaymentStub:
        # TODO: интеграция реальной оплаты (ЮKassa / Stripe / крипто-эквайринг).
        # Здесь вместо простого перевода статуса в PENDING_MANUAL_PAYMENT нужно
        # будет вызвать API платёжного шлюза, сохранить его payment_id/ссылку на
        # оплату и слушать вебхук подтверждения вместо ручной кнопки админа.
        async with self._uow_factory() as uow:
            order = await uow.orders.get(order_id)
            if order is None:
                raise ValueError(f"Order {order_id} not found")
            order.status = OrderStatus.PENDING_MANUAL_PAYMENT
            await uow.commit()
            return PaymentStub(order_id=order.id, status=order.status)
