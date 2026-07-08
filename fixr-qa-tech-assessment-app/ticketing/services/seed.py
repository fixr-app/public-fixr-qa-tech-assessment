"""Demo seed state. Shared by the `seed_demo_data` management command and the
POST /api/test/reset/ endpoint so the assessment can reset to a known fixture."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ticketing.models import Event, Order, OrderSeat, Seat

ROWS = "ABCDEFGHIJ"  # 10 rows
COLS = range(1, 11)  # 10 columns -> 100 seats
PRE_SOLD_LABELS = ["A1", "A2", "B5", "C10"]
PRE_HELD_LABELS = ["D1", "D2", "D3"]


@transaction.atomic
def reset_and_seed() -> dict:
    OrderSeat.objects.all().delete()
    Order.objects.all().delete()
    Seat.objects.all().delete()
    Event.objects.all().delete()

    event = Event.objects.create(name="Demo Arena")

    seats_by_label: dict[str, Seat] = {}
    for row in ROWS:
        for col in COLS:
            label = f"{row}{col}"
            seats_by_label[label] = Seat.objects.create(
                event=event, label=label, status=Seat.Status.AVAILABLE
            )

    # A handful pre-sold.
    for label in PRE_SOLD_LABELS:
        seat = seats_by_label[label]
        seat.status = Seat.Status.SOLD
        seat.save(update_fields=["status"])

    # One pre-held order.
    held_order = Order.objects.create(
        event=event,
        status=Order.Status.HELD,
        hold_expires_at=timezone.now()
        + timedelta(seconds=settings.HOLD_DURATION_SECONDS),
    )
    for label in PRE_HELD_LABELS:
        seat = seats_by_label[label]
        seat.status = Seat.Status.HELD
        seat.save(update_fields=["status"])
        OrderSeat.objects.create(order=held_order, seat=seat)

    return {"event_id": event.id, "held_order_id": held_order.id}
