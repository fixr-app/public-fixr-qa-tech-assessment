from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC


def tid(name):
    return (By.CSS_SELECTOR, f'[data-testid="{name}"]')


def first_available_labels(driver, n):
    seats = driver.find_elements(By.CSS_SELECTOR, '[data-status="available"]')
    return [s.get_attribute("data-testid").removeprefix("seat-") for s in seats[:n]]


def hold_seats(driver, wait, labels):
    for label in labels:
        driver.find_element(*tid(f"seat-{label}")).click()
    driver.find_element(*tid("place-hold-btn")).click()
    wait(driver).until(EC.presence_of_element_located(tid("order-status")))


def test_happy_path(driver, wait, base_url):
    labels = first_available_labels(driver, 2)
    hold_seats(driver, wait, labels)
    assert driver.find_element(*tid("order-status")).text == "held"
    driver.find_element(*tid("token-tok_success")).click()
    driver.find_element(*tid("checkout-btn")).click()
    wait(driver).until(lambda d: d.find_element(*tid("order-status")).text == "paid")
    for label in labels:
        assert driver.find_element(*tid(f"order-seat-{label}")).get_attribute("data-status") == "sold"


def test_held_seat_is_disabled(driver, wait, base_url):
    seats_url = driver.current_url  # reset left us on the seeded event's seat grid
    labels = first_available_labels(driver, 1)
    label = labels[0]
    hold_seats(driver, wait, labels)
    driver.get(seats_url)
    wait(driver).until(EC.presence_of_element_located(tid("seat-grid")))
    seat = driver.find_element(*tid(f"seat-{label}"))
    assert seat.get_attribute("data-status") == "held"
    assert seat.get_attribute("disabled") is not None


def test_idempotent_double_checkout(driver, wait, base_url):
    labels = first_available_labels(driver, 1)
    hold_seats(driver, wait, labels)
    key_before = driver.find_element(*tid("idempotency-key")).text
    driver.find_element(*tid("token-tok_success")).click()
    driver.find_element(*tid("checkout-btn")).click()
    wait(driver).until(lambda d: d.find_element(*tid("order-status")).text == "paid")
    driver.find_element(*tid("checkout-btn")).click()  # same key -> replay
    # Still paid, no error banner.
    assert driver.find_element(*tid("order-status")).text == "paid"
    assert not driver.find_elements(*tid("error-banner"))
    assert driver.find_element(*tid("idempotency-key")).text == key_before


def test_payment_declined_keeps_hold(driver, wait, base_url):
    labels = first_available_labels(driver, 1)
    hold_seats(driver, wait, labels)
    driver.find_element(*tid("token-tok_decline")).click()
    driver.find_element(*tid("checkout-btn")).click()
    wait(driver).until(EC.presence_of_element_located(tid("error-banner")))
    assert driver.find_element(*tid("error-code")).text == "payment_declined"
    assert driver.find_element(*tid("order-status")).text == "held"


def test_force_expire_then_checkout_fails(driver, wait, base_url):
    labels = first_available_labels(driver, 1)
    hold_seats(driver, wait, labels)
    driver.find_element(*tid("expire-btn")).click()
    wait(driver).until(lambda d: d.find_element(*tid("order-status")).text == "expired")
    driver.find_element(*tid("token-tok_success")).click()
    driver.find_element(*tid("checkout-btn")).click()
    wait(driver).until(EC.presence_of_element_located(tid("error-banner")))
    assert driver.find_element(*tid("error-code")).text in {"hold_expired", "order_not_payable"}
