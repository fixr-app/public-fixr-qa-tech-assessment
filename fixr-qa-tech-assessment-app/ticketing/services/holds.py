"""Seat-hold lifecycle: creation (with the 1-6 seat rule and the
seat-availability invariant) and release. Seat availability is re-checked before
any state change; release locks the order before freeing its seats."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ticketing.exceptions import (
    EventNotFoundError,
    InvalidSeatCountError,
    OrderNotFoundError,
    OrderNotReleasableError,
    SeatNotFoundError,
    SeatUnavailableError,
)
from ticketing.models import Event, Order, OrderSeat, Seat

MIN_SEATS = 1
MAX_SEATS = 6


@transaction.atomic
def create_hold(event_id: int, seat_ids: list[int]) -> Order:
    distinct_ids = sorted(set(seat_ids))  # dedupe + deterministic order
    if not (MIN_SEATS <= len(distinct_ids) <= MAX_SEATS):
        raise InvalidSeatCountError()

    if not Event.objects.filter(pk=event_id).exists():
        raise EventNotFoundError()

    # Load the candidate seats in id order.
    seats = list(
        Seat.objects.filter(pk__in=distinct_ids, event_id=event_id)
        .order_by("pk")
    )
    if len(seats) != len(distinct_ids):
        raise SeatNotFoundError()

    # Defensive re-check: every seat must still be available.
    if any(seat.status != Seat.Status.AVAILABLE for seat in seats):
        raise SeatUnavailableError()

    order = Order.objects.create(
        event_id=event_id,
        status=Order.Status.HELD,
        hold_expires_at=timezone.now()
        + timedelta(seconds=settings.HOLD_DURATION_SECONDS),
    )
    OrderSeat.objects.bulk_create(
        [OrderSeat(order=order, seat=seat) for seat in seats]
    )
    Seat.objects.filter(pk__in=[s.pk for s in seats]).update(
        status=Seat.Status.HELD
    )
    return order


@transaction.atomic
def release_order(order_id: int) -> Order:
    order = Order.objects.select_for_update().filter(pk=order_id).first()
    if order is None:
        raise OrderNotFoundError()
    if order.status != Order.Status.HELD:
        raise OrderNotReleasableError()

    order.status = Order.Status.RELEASED
    order.save(update_fields=["status"])
    Seat.objects.filter(order_seats__order=order).update(
        status=Seat.Status.AVAILABLE
    )
    return order
