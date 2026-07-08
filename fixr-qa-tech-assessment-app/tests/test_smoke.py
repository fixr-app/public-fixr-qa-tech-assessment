"""Minimal smoke / verification tests for our own confidence.
These are NOT the candidate suite — candidates write the real tests."""
import time
from datetime import timedelta

import pytest
from django.db import IntegrityError
from django.utils import timezone

from ticketing import exceptions as exc
from ticketing.models import Event, Order, OrderSeat, Seat
from ticketing.services import checkout, expiry, holds, payments, seed


@pytest.fixture
def event_with_seats(db):
    event = Event.objects.create(name="Demo")
    seats = [
        Seat.objects.create(event=event, label=f"A{i}", status=Seat.Status.AVAILABLE)
        for i in range(1, 11)
    ]
    return event, seats


@pytest.mark.django_db
def test_seat_label_unique_per_event():
    event = Event.objects.create(name="Demo")
    Seat.objects.create(event=event, label="A1", status=Seat.Status.AVAILABLE)
    with pytest.raises(IntegrityError):
        Seat.objects.create(event=event, label="A1", status=Seat.Status.AVAILABLE)


@pytest.mark.django_db
def test_order_idempotency_key_unique_when_set():
    event = Event.objects.create(name="Demo")
    Order.objects.create(event=event, status=Order.Status.PAID, idempotency_key="k1")
    with pytest.raises(IntegrityError):
        Order.objects.create(event=event, status=Order.Status.PAID, idempotency_key="k1")


@pytest.mark.django_db
def test_multiple_orders_allow_null_idempotency_key():
    event = Event.objects.create(name="Demo")
    Order.objects.create(event=event, status=Order.Status.HELD)
    Order.objects.create(event=event, status=Order.Status.HELD)  # no IntegrityError


# --- Task 3: domain exceptions ------------------------------------------------


def test_domain_exceptions_carry_code_and_status():
    e = exc.SeatUnavailableError()
    assert e.error_code == "seat_unavailable"
    assert e.status_code == 409
    assert isinstance(e.detail, str) and e.detail
    assert isinstance(e, exc.DomainError)


def test_domain_exception_detail_override():
    e = exc.SeatUnavailableError("Seat 12 is gone")
    assert e.detail == "Seat 12 is gone"
    assert e.error_code == "seat_unavailable"


# --- Task 4: mock payment provider --------------------------------------------


def test_resolve_payment_success_returns_none():
    assert payments.resolve_payment("tok_success") is None


def test_resolve_payment_decline_raises():
    with pytest.raises(exc.PaymentDeclinedError):
        payments.resolve_payment("tok_decline")


def test_resolve_payment_timeout_raises():
    with pytest.raises(exc.PaymentTimeoutError):
        payments.resolve_payment("tok_timeout")


def test_resolve_payment_unknown_token_declines():
    with pytest.raises(exc.PaymentDeclinedError):
        payments.resolve_payment("garbage")


def test_resolve_payment_delay_sleeps_then_succeeds():
    start = time.monotonic()
    assert payments.resolve_payment("tok_delay_1") is None
    assert time.monotonic() - start >= 1.0


# --- Task 5: hold + release service -------------------------------------------


@pytest.mark.django_db
def test_create_hold_happy_path(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id, seats[1].id])
    assert order.status == Order.Status.HELD
    assert order.hold_expires_at > timezone.now()
    assert OrderSeat.objects.filter(order=order).count() == 2
    for s in seats[:2]:
        s.refresh_from_db()
        assert s.status == Seat.Status.HELD


@pytest.mark.django_db
@pytest.mark.parametrize("count", [0, 7])
def test_create_hold_rejects_bad_seat_count(event_with_seats, count):
    event, seats = event_with_seats
    seat_ids = [s.id for s in seats[:count]]
    with pytest.raises(exc.InvalidSeatCountError):
        holds.create_hold(event.id, seat_ids)


@pytest.mark.django_db
def test_create_hold_event_not_found(event_with_seats):
    _, seats = event_with_seats
    with pytest.raises(exc.EventNotFoundError):
        holds.create_hold(999999, [seats[0].id])


@pytest.mark.django_db
def test_create_hold_seat_not_found(event_with_seats):
    event, seats = event_with_seats
    with pytest.raises(exc.SeatNotFoundError):
        holds.create_hold(event.id, [seats[0].id, 999999])


@pytest.mark.django_db
def test_create_hold_seat_unavailable(event_with_seats):
    event, seats = event_with_seats
    holds.create_hold(event.id, [seats[0].id])
    with pytest.raises(exc.SeatUnavailableError):
        holds.create_hold(event.id, [seats[0].id])


@pytest.mark.django_db
def test_release_frees_seats(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    released = holds.release_order(order.id)
    assert released.status == Order.Status.RELEASED
    seats[0].refresh_from_db()
    assert seats[0].status == Seat.Status.AVAILABLE


@pytest.mark.django_db
def test_release_non_held_order_rejected(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    holds.release_order(order.id)
    with pytest.raises(exc.OrderNotReleasableError):
        holds.release_order(order.id)


# --- Task 6: expiry service ---------------------------------------------------


@pytest.mark.django_db
def test_expire_due_holds_frees_seats(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    Order.objects.filter(pk=order.id).update(
        hold_expires_at=timezone.now() - timedelta(seconds=1)
    )
    count = expiry.expire_due_holds()
    assert count == 1
    order.refresh_from_db()
    seats[0].refresh_from_db()
    assert order.status == Order.Status.EXPIRED
    assert seats[0].status == Seat.Status.AVAILABLE


@pytest.mark.django_db
def test_expire_due_holds_ignores_future_holds(event_with_seats):
    event, seats = event_with_seats
    holds.create_hold(event.id, [seats[0].id])  # expires in 2s (conftest)
    assert expiry.expire_due_holds() == 0


@pytest.mark.django_db
def test_expire_order_forces_immediate_expiry(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])  # not yet past deadline
    result = expiry.expire_order(order.id)
    assert result.status == Order.Status.EXPIRED
    seats[0].refresh_from_db()
    assert seats[0].status == Seat.Status.AVAILABLE


@pytest.mark.django_db
def test_expire_order_non_held_is_noop(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    holds.release_order(order.id)
    result = expiry.expire_order(order.id)
    assert result.status == Order.Status.RELEASED  # unchanged


# --- Task 7: checkout service -------------------------------------------------


@pytest.mark.django_db
def test_checkout_success_sells_seats(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    result = checkout.checkout_order(order.id, "key-1", "tok_success")
    assert result.status == Order.Status.PAID
    seats[0].refresh_from_db()
    assert seats[0].status == Seat.Status.SOLD


@pytest.mark.django_db
def test_checkout_declined_keeps_hold(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    with pytest.raises(exc.PaymentDeclinedError):
        checkout.checkout_order(order.id, "key-2", "tok_decline")
    order.refresh_from_db()
    seats[0].refresh_from_db()
    assert order.status == Order.Status.HELD
    assert seats[0].status == Seat.Status.HELD


@pytest.mark.django_db
def test_checkout_timeout_keeps_hold(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    with pytest.raises(exc.PaymentTimeoutError):
        checkout.checkout_order(order.id, "key-3", "tok_timeout")
    order.refresh_from_db()
    assert order.status == Order.Status.HELD


@pytest.mark.django_db
def test_checkout_expired_hold_fails_and_frees_seats(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    Order.objects.filter(pk=order.id).update(
        hold_expires_at=timezone.now() - timedelta(seconds=1)
    )
    with pytest.raises(exc.HoldExpiredError):
        checkout.checkout_order(order.id, "key-4", "tok_success")
    order.refresh_from_db()
    seats[0].refresh_from_db()
    assert order.status == Order.Status.EXPIRED
    assert seats[0].status == Seat.Status.AVAILABLE


@pytest.mark.django_db
def test_checkout_non_held_order_not_payable(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    holds.release_order(order.id)
    with pytest.raises(exc.OrderNotPayableError):
        checkout.checkout_order(order.id, "key-5", "tok_success")


@pytest.mark.django_db
def test_checkout_idempotent_replay(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    first = checkout.checkout_order(order.id, "key-6", "tok_success")
    second = checkout.checkout_order(order.id, "key-6", "tok_success")
    assert first.id == second.id
    assert second.status == Order.Status.PAID
    assert Seat.objects.filter(status=Seat.Status.SOLD).count() == 1


@pytest.mark.django_db
def test_checkout_same_key_different_token_conflicts(event_with_seats):
    event, seats = event_with_seats
    order = holds.create_hold(event.id, [seats[0].id])
    checkout.checkout_order(order.id, "key-7", "tok_success")
    with pytest.raises(exc.IdempotencyKeyConflictError):
        checkout.checkout_order(order.id, "key-7", "tok_decline")


@pytest.mark.django_db
def test_checkout_key_reused_on_different_order_conflicts(event_with_seats):
    event, seats = event_with_seats
    order_a = holds.create_hold(event.id, [seats[0].id])
    order_b = holds.create_hold(event.id, [seats[1].id])
    checkout.checkout_order(order_a.id, "key-8", "tok_success")
    with pytest.raises(exc.IdempotencyKeyConflictError):
        checkout.checkout_order(order_b.id, "key-8", "tok_success")


# --- Task 8: seed / reset -----------------------------------------------------


@pytest.mark.django_db
def test_reset_and_seed_creates_expected_state():
    result = seed.reset_and_seed()
    event = Event.objects.get(pk=result["event_id"])
    assert event.seats.count() == 100
    assert event.seats.filter(label="A1").exists()
    assert event.seats.filter(label="J10").exists()
    assert Seat.objects.filter(status=Seat.Status.SOLD).count() >= 1
    held = Order.objects.get(pk=result["held_order_id"])
    assert held.status == Order.Status.HELD
    assert held.order_seats.count() >= 1
    # Re-seeding wipes and rebuilds: still exactly 100 seats, one event.
    seed.reset_and_seed()
    assert Event.objects.count() == 1
    assert Seat.objects.count() == 100


# --- Task 9: exception handler ------------------------------------------------


def test_handler_maps_domain_error():
    from ticketing.error_handling import domain_exception_handler

    response = domain_exception_handler(exc.SeatUnavailableError(), {})
    assert response.status_code == 409
    assert response.data == {
        "error_code": "seat_unavailable",
        "detail": "One or more seats are no longer available.",
    }


def test_handler_normalizes_drf_error():
    from rest_framework.exceptions import NotFound

    from ticketing.error_handling import domain_exception_handler

    response = domain_exception_handler(NotFound("nope"), {})
    assert response.status_code == 404
    assert "error_code" in response.data and "detail" in response.data


# --- Task 10: API endpoints ---------------------------------------------------


@pytest.fixture
def client():
    from rest_framework.test import APIClient

    return APIClient()


@pytest.mark.django_db
def test_api_happy_path_hold_then_checkout(client, event_with_seats):
    event, seats = event_with_seats
    resp = client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id, seats[1].id]},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    order_id = resp.data["id"]
    assert resp.data["status"] == "held"
    assert resp.data["hold_expires_at"] is not None

    resp = client.post(
        f"/api/orders/{order_id}/checkout/",
        {"payment_token": "tok_success"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="api-key-1",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["status"] == "paid"

    resp = client.get(f"/api/events/{event.id}/seats/")
    sold = [s for s in resp.data if s["status"] == "sold"]
    assert len(sold) == 2


@pytest.mark.django_db
def test_api_conflicting_hold_returns_409(client, event_with_seats):
    event, seats = event_with_seats
    client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id]},
        format="json",
    )
    resp = client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id]},
        format="json",
    )
    assert resp.status_code == 409
    assert resp.data["error_code"] == "seat_unavailable"


@pytest.mark.django_db
def test_api_checkout_requires_idempotency_key(client, event_with_seats):
    event, seats = event_with_seats
    resp = client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id]},
        format="json",
    )
    order_id = resp.data["id"]
    resp = client.post(
        f"/api/orders/{order_id}/checkout/",
        {"payment_token": "tok_success"},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["error_code"] == "missing_idempotency_key"


@pytest.mark.django_db
def test_api_idempotent_checkout_replays(client, event_with_seats):
    event, seats = event_with_seats
    resp = client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id]},
        format="json",
    )
    order_id = resp.data["id"]
    kwargs = dict(
        path=f"/api/orders/{order_id}/checkout/",
        data={"payment_token": "tok_success"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="api-key-2",
    )
    first = client.post(**kwargs)
    second = client.post(**kwargs)
    assert first.status_code == second.status_code == 200
    assert first.data["id"] == second.data["id"]
    assert Seat.objects.filter(status=Seat.Status.SOLD).count() == 1


@pytest.mark.django_db
def test_api_reset_endpoint(client):
    resp = client.post("/api/test/reset/", format="json")
    assert resp.status_code == 200
    assert Seat.objects.count() == 100


@pytest.mark.django_db
def test_api_expire_holds_endpoint(client, event_with_seats):
    event, seats = event_with_seats
    resp = client.post(
        "/api/orders/",
        {"event_id": event.id, "seat_ids": [seats[0].id]},
        format="json",
    )
    order_id = resp.data["id"]
    resp = client.post(
        "/api/test/expire-holds/", {"order_id": order_id}, format="json"
    )
    assert resp.status_code == 200
    seats[0].refresh_from_db()
    assert seats[0].status == Seat.Status.AVAILABLE
