class DomainError(Exception):
    """Base for all service-layer domain errors. Carries the HTTP-agnostic
    contract (error_code + a default human detail). The view layer is the only
    place that turns these into HTTP responses."""

    error_code = "domain_error"
    status_code = 400
    detail = "A domain error occurred."

    def __init__(self, detail: str | None = None):
        self.detail = detail or type(self).detail
        super().__init__(self.detail)


class InvalidSeatCountError(DomainError):
    error_code = "invalid_seat_count"
    status_code = 400
    detail = "An order must hold between 1 and 6 seats."


class EventNotFoundError(DomainError):
    error_code = "event_not_found"
    status_code = 404
    detail = "Event not found."


class SeatNotFoundError(DomainError):
    error_code = "seat_not_found"
    status_code = 404
    detail = "One or more seats were not found for this event."


class SeatUnavailableError(DomainError):
    error_code = "seat_unavailable"
    status_code = 409
    detail = "One or more seats are no longer available."


class OrderNotFoundError(DomainError):
    error_code = "order_not_found"
    status_code = 404
    detail = "Order not found."


class OrderNotReleasableError(DomainError):
    error_code = "order_not_releasable"
    status_code = 409
    detail = "Only orders in the 'held' state can be released."


class HoldExpiredError(DomainError):
    error_code = "hold_expired"
    status_code = 409
    detail = "The hold has expired; the seats have been released."


class OrderNotPayableError(DomainError):
    error_code = "order_not_payable"
    status_code = 409
    detail = "Only orders in the 'held' state can be checked out."


class PaymentDeclinedError(DomainError):
    error_code = "payment_declined"
    status_code = 402
    detail = "Payment was declined."


class PaymentTimeoutError(DomainError):
    error_code = "payment_timeout"
    status_code = 504
    detail = "The payment provider timed out; the order remains held."


class IdempotencyKeyConflictError(DomainError):
    error_code = "idempotency_key_conflict"
    status_code = 409
    detail = "This Idempotency-Key was already used with different parameters."
