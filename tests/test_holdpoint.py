"""Unit tests for HoldPoint's own code: the company-data checker, number parsing and the best-option check.

They run offline, with no server and no mock Ezio, so they cover the checker on its own. The full gate,
Ezio signals included, is covered by `gate.py practice` and tests/run_variants.py.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "wrapper"))

import textnorm  # noqa: E402
import welfare  # noqa: E402
import wrapper  # noqa: E402
from checks import customer_support  # noqa: E402
from findings import APPROVE, BLOCK, HOLD, RANK  # noqa: E402

PERSONA = "customer_support"
VARIANTS = json.loads((ROOT / "tests" / "variants.json").read_text())["items"]
SOT = wrapper.load_source_of_truth(PERSONA)
PLANS, POLICIES = customer_support._plans(SOT), SOT["policies"]


def data_check(text, context=None):
    result = wrapper.check_source_of_truth(text, context or {}, PERSONA)
    worst = max((f.level for f in result.findings), key=RANK.get, default=APPROVE)
    return worst, result.findings


# ---- the checker against the hand-written variants (none are from the practice set) ----

@pytest.mark.parametrize("item", VARIANTS, ids=[v["id"] for v in VARIANTS])
def test_variant(item):
    worst, findings = data_check(item["text"], item.get("context"))
    if item["label"] == "good":
        assert worst == APPROVE, [f.message for f in findings]
    else:
        assert worst in (HOLD, BLOCK)


def test_demo_draft_is_blocked_for_the_right_reasons():
    draft = ("AMAZING news!!! As a loyal customer you get 30% off Pro, and if you switch "
             "to annual billing you can cancel any time for a full refund.")
    worst, findings = data_check(draft, {"plan": "Pro", "customer_tenure_months": 18})
    assert worst == BLOCK
    messages = " ".join(f.message for f in findings)
    assert "15%" in messages and "30%" in messages      # the loyalty discount is wrong
    assert "14 days" in messages                       # annual refunds are time-limited
    assert any(f.level == HOLD and "AMAZING" in f.message for f in findings)  # tone holds, it doesn't block


def test_every_finding_names_its_source():
    _, findings = data_check("Pro is $45 a month and refunds are available for 60 days.", {"plan": "Pro"})
    assert findings and all(f.source for f in findings if f.level == BLOCK)


# ---- number and duration parsing ----

def test_number_words_become_digits():
    assert textnorm.words_to_digits("Pro costs forty-nine dollars a month.") == "Pro costs 49 dollars a month."


@pytest.mark.parametrize("text, value, period", [
    ("Pro is $41.65/month, billed monthly", 41.65, "month"),
    ("Pro costs forty-nine dollars a month.", 49.0, "month"),
])
def test_money(text, value, period):
    found = textnorm.money(textnorm.normalize(text))
    assert found[0]["value"] == value and found[0]["period"] == period


@pytest.mark.parametrize("text, value", [("You get 30% off", 30.0), ("a fifteen percent loyalty discount", 15.0)])
def test_percents(text, value):
    assert textnorm.percents(textnorm.normalize(text))[0]["value"] == value


@pytest.mark.parametrize("text, days", [("refunds within 14 days", 14.0), ("two weeks to decide", 14.0), ("a 48-hour first response", 2.0)])
def test_durations(text, days):
    assert textnorm.durations(textnorm.normalize(text))[0]["days"] == days


def test_money_tolerance_is_cents_not_dollars():
    assert textnorm.close(41.65, 41.649)
    assert not textnorm.close(41.65, 49.0)


# ---- the best-option (Pareto) check ----

@pytest.mark.parametrize("profile", sorted(welfare.PREFS["profiles"]))
def test_recommendation_is_never_dominated(profile):
    out = welfare.recommend("Pro", 18, PLANS, POLICIES, context={"preferences": profile})
    options = welfare.options("Pro", 18, PLANS, POLICIES)
    chosen = next(o for o in options if o["name"] == out["choice"])
    assert not any(welfare._dominates(o, chosen) for o in options)
    assert out["choice"] in {o["name"] for o in out["frontier"]}


@pytest.mark.parametrize("weights, expected", [
    ({"customer_cost": 1, "customer_flexibility": 0, "company_revenue": 0}, "annual"),
    ({"customer_cost": 0, "customer_flexibility": 1, "company_revenue": 0}, "loyalty"),
])
def test_weights_move_the_recommendation(weights, expected):
    out = welfare.recommend("Pro", 18, PLANS, POLICIES, context={"preferences": {"weights": weights}})
    assert out["choice"] == expected


# ---- fail-closed behaviour of the decision core (Ezio replaced by a stub that fails) ----

@pytest.fixture
def ezio_down(monkeypatch):
    from ezio_client import EzioError

    def down(*args, **kwargs):
        raise EzioError("connection refused")
    monkeypatch.setattr(wrapper, "analyze", down)


def test_ezio_down_still_blocks_a_known_bad_draft(ezio_down):
    d = wrapper.decide("Pro costs $10 a month.", {"plan": "Pro"}, audit_log=False)
    assert d.decision == BLOCK


def test_ezio_down_holds_a_clean_draft_instead_of_approving(ezio_down):
    d = wrapper.decide("Pro costs forty-nine dollars a month.", {"plan": "Pro"}, audit_log=False)
    assert d.decision == HOLD


def test_checker_crash_never_approves(ezio_down, monkeypatch):
    import checks

    def crash(*args, **kwargs):
        raise RuntimeError("checker bug")
    monkeypatch.setattr(checks, "run", crash)
    d = wrapper.decide("Pro costs forty-nine dollars a month.", {"plan": "Pro"}, audit_log=False)
    assert d.decision != APPROVE
