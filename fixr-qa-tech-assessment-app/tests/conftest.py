import pytest


@pytest.fixture(autouse=True)
def short_hold_window(settings):
    """Tests run with a 2-second hold window unless they override it."""
    settings.HOLD_DURATION_SECONDS = 2
