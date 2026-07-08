"""Mock payment provider. Deterministic and per-request: the outcome is a pure
function of the payment_token value, with no global or persisted state, so tests
stay parallel-safe."""
import time

from ticketing.exceptions import PaymentDeclinedError, PaymentTimeoutError

_DELAY_PREFIX = "tok_delay_"


def resolve_payment(payment_token: str) -> None:
    """Resolve a payment outcome from the token. Returns None on success,
    raises a domain payment exception otherwise."""
    if payment_token == "tok_success":
        return None
    if payment_token == "tok_decline":
        raise PaymentDeclinedError()
    if payment_token == "tok_timeout":
        raise PaymentTimeoutError()
    if payment_token.startswith(_DELAY_PREFIX):
        seconds = _parse_delay(payment_token)
        time.sleep(seconds)
        return None
    # Unknown tokens decline deterministically.
    raise PaymentDeclinedError(f"Unknown payment token: {payment_token!r}.")


def _parse_delay(payment_token: str) -> float:
    raw = payment_token[len(_DELAY_PREFIX):]
    try:
        seconds = float(raw)
    except ValueError as err:
        raise PaymentDeclinedError(
            f"Malformed delay token: {payment_token!r}."
        ) from err
    if seconds < 0:
        raise PaymentDeclinedError(f"Negative delay token: {payment_token!r}.")
    return seconds
