"""Hold expiry. A hold past its deadline returns its seats to available and the
order becomes 'expired'. Driven explicitly (test endpoint / checkout start-check)
rather than by a background job, so expiry is deterministic and testable."""
from django.db import transaction
from django.utils import timezone

from ticketing.exceptions import OrderNotFoundError
from ticketing.models import Order, Seat


def _expire_locked(order: Order) -> None:
    """Expire an order that the caller has already locked (select_for_update)."""
    order.status = Order.Status.EXPIRED
    order.save(update_fields=["status"])
    Seat.objects.filter(order_seats__order=order).update(
        status=Seat.Status.AVAILABLE
    )


@transaction.atomic
def expire_due_holds(now=None) -> int:
    now = now or timezone.now()
    due = (
        Order.objects.select_for_update()
        .filter(status=Order.Status.HELD, hold_expires_at__lte=now)
        .order_by("pk")
    )
    expired = 0
    for order in due:
        _expire_locked(order)
        expired += 1
    return expired


@transaction.atomic
def expire_order(order_id: int) -> Order:
    order = Order.objects.select_for_update().filter(pk=order_id).first()
    if order is None:
        raise OrderNotFoundError()
    if order.status == Order.Status.HELD:
        _expire_locked(order)
    return order
