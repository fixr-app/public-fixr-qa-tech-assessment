"""Candidate API test suite — seat hold → checkout.

This is YOUR starting point (see ASSESSMENT.md, section "What to produce").
Replace the placeholder below with your focused pytest suite. Cover at least:
  - one timing/expiry case (use POST /api/test/expire-holds/ or a low
    HOLD_DURATION_SECONDS — avoid real sleeps where a hook exists)
  - payment outcomes: tok_decline and tok_timeout keep the hold
  - idempotent checkout: same Idempotency-Key replays; conflicting reuse is rejected
  - any other critical paths you find important

Run with:  pytest tests/test_candidate_checkout.py -v
Reference (do not edit): tests/test_smoke.py  ·  see README "Business rules".
"""
import pytest


@pytest.mark.skip(reason="Candidate placeholder — replace with your test suite.")
def test_placeholder():
    ...
