import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.environ.get("WEBAPP_BASE_URL", "http://localhost:3000")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture
def driver():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1200,1000")
    d = webdriver.Chrome(options=opts)  # Selenium Manager fetches the driver
    d.implicitly_wait(2)
    yield d
    d.quit()


@pytest.fixture
def wait():
    def _wait(driver, timeout=10):
        return WebDriverWait(driver, timeout)
    return _wait


@pytest.fixture(autouse=True)
def reset_demo(driver, base_url):
    """Start every test from clean, seeded state via the UI reset button.

    Reset deletes + recreates data, so the event id climbs across runs; the UI
    navigates by the id reset returns. Tests read the current seat-grid URL
    instead of hardcoding an event id.
    """
    driver.get(base_url)
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="reset-demo-btn"]'))
    ).click()
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="seat-grid"]'))
    )
