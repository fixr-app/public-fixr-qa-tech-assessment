"""Checkout: resolve payment and sell held seats, atomically and idempotently.

Locking order matters: we lock the target order FIRST, then run the global
idempotency lookup. This way a second concurrent checkout with the same key on
the same order blocks until the first commits, then observes the recorded key
and replays instead of double-charging.

The expiry case is handled inside the atomic block but signalled *after* it
commits: expiring a hold is a real state change that must persist, whereas
raising inside the transaction would roll it back. A declined/timed-out payment,
by contrast, *should* roll back, leaving the order held."""
from django.db import IntegrityError, transaction
from django.utils import timezone

from ticketing.exceptions import (
    HoldExpiredError,
    IdempotencyKeyConflictError,
    OrderNotFoundError,
    OrderNotPayableError,
)
from ticketing.models import Order, Seat
from ticketing.services.expiry import _expire_locked
from ticketing.services.payments import resolve_payment


def checkout_order(order_id: int, idempotency_key: str, payment_token: str) -> Order:
    expired = False
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(pk=order_id).first()
        if order is None:
            raise OrderNotFoundError()

        # Global idempotency: has this key been recorded on a completed checkout?
        existing = Order.objects.filter(idempotency_key=idempotency_key).first()
        if existing is not None:
            if existing.pk != order.pk or existing.payment_token != payment_token:
                raise IdempotencyKeyConflictError()
            return order  # replay: same key, same order, same token

        # Expiry start-check, under lock. Persist the expiry (commit), raise after.
        if (
            order.status == Order.Status.HELD
            and order.hold_expires_at is not None
            and order.hold_expires_at <= timezone.now()
        ):
            _expire_locked(order)
            expired = True
        elif order.status != Order.Status.HELD:
            raise OrderNotPayableError()
        else:
            # Payment. Declined/timeout propagate and roll back: the order stays
            # held and no idempotency key is recorded (a retry is allowed).
            resolve_payment(payment_token)

            order.status = Order.Status.PAID
            order.idempotency_key = idempotency_key
            order.payment_token = payment_token
            try:
                order.save(
                    update_fields=["status", "idempotency_key", "payment_token"]
                )
            except IntegrityError as err:
                # Concurrent checkout recorded the same key on another order first.
                raise IdempotencyKeyConflictError() from err

            Seat.objects.filter(order_seats__order=order).update(
                status=Seat.Status.SOLD
            )
            return order

    if expired:
        raise HoldExpiredError()
