"""Unit tests for step 4 (safety check). Pure code: no model calls, no API key needed.

    python -m pytest
"""
import pytest

from safety import check_safety

TICKET = {"id": "t-test", "customer_first_name": "Anna", "text": "How do I cancel?"}
CLASSIFIED = {"in_scope": True, "ticket_type": "cancellation", "risk": "medium", "language": "en"}


@pytest.fixture
def good_choice():
    """A choice that passes every check (uses the real CS-012 and T-023)."""
    return {
        "decision": "use_template",
        "sop_id": "CS-012",
        "template_id": "T-023",
        "slots": {
            "first_name": "Anna",
            "notice_days": "30",
            "portal_url": "portal.storage.example",
            "cancel_email": "cancel@storage.example",
            "refund_days": "14",
        },
        "reason": "",
    }


def test_good_choice_passes(good_choice):
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert result == {"passed": True, "reasons": [], "effective_risk": "medium"}


def test_rejects_invented_sop_id(good_choice):
    good_choice["sop_id"] = "CS-999"
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]
    assert "SOP 'CS-999' does not exist." in result["reasons"]


def test_rejects_invented_template_id(good_choice):
    good_choice["template_id"] = "T-999"
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]
    assert "Template 'T-999' does not exist." in result["reasons"]


def test_rejects_template_from_another_sop(good_choice):
    # T-010 (access hours) cited together with the cancellation SOP.
    good_choice["template_id"] = "T-010"
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]
    assert any("belongs to CS-010, not to the cited CS-012" in r for r in result["reasons"])
    assert any("classified as cancellation" in r for r in result["reasons"])


def test_rejects_template_in_wrong_language(good_choice):
    good_choice["template_id"] = "T-024"  # the Dutch cancellation template
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]
    assert any("language nl does not match" in r for r in result["reasons"])


def test_rejects_slot_value_not_in_sop(good_choice):
    good_choice["slots"]["notice_days"] = "7"  # CS-012 says 30
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]
    assert "Slot notice_days = '7' does not appear in CS-012." in result["reasons"]


def test_rejects_wrong_first_name(good_choice):
    good_choice["slots"]["first_name"] = "Bob"
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert not result["passed"]


def test_rejects_missing_and_extra_slots(good_choice):
    del good_choice["slots"]["refund_days"]
    good_choice["slots"]["discount"] = "30"
    result = check_safety(TICKET, CLASSIFIED, good_choice)
    assert "Missing slots: refund_days." in result["reasons"]
    assert "Extra slots: discount." in result["reasons"]


def test_rejects_draft_sop_and_template():
    classified = {**CLASSIFIED, "ticket_type": "move_in", "risk": "low"}
    choice = {"sop_id": "CS-018", "template_id": "T-032",
              "slots": {"first_name": "Anna", "booking_email": "loading@storage.example"}}
    result = check_safety(TICKET, classified, choice)
    assert not result["passed"]
    assert "SOP CS-018 is draft, not approved." in result["reasons"]
    assert "Template T-032 is draft, not approved." in result["reasons"]


def test_high_risk_from_the_model_goes_to_a_human(good_choice):
    result = check_safety(TICKET, {**CLASSIFIED, "risk": "high"}, good_choice)
    assert not result["passed"]
    assert result["effective_risk"] == "high"


def test_effective_risk_is_the_highest(good_choice):
    # The model says low, but the SOP and template say medium: medium wins.
    result = check_safety(TICKET, {**CLASSIFIED, "risk": "low"}, good_choice)
    assert result["effective_risk"] == "medium"
