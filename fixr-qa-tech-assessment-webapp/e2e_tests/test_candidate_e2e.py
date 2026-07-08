"""Candidate end-to-end browser test (see ASSESSMENT.md, "What to produce").

Drive the real UI via the data-testid contract (webapp README) — e.g.
select 1-6 available seats -> place-hold-btn -> pick a token -> checkout-btn,
asserting order-status and seat data-status. One solid E2E is enough; the
depth of coverage belongs in the API suite.

Use whatever E2E framework you prefer (Selenium, Playwright, ...). If you
stick with Selenium, the starter suite in ../selenium_tests ships ready
driver/wait/base_url/reset fixtures (conftest.py) you can reuse — the
simplest path is to place your test there so pytest picks up that conftest.
Otherwise wire up your own setup here and document how to run it in
SUBMISSION.md.

Reference (do not edit): ../selenium_tests/test_flows.py.
"""
import pytest


@pytest.mark.skip(reason="Candidate placeholder — replace with your E2E test.")
def test_placeholder():
    ...
