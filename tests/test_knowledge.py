"""Checks on the SOP and template files. No model calls."""
from compose import SLOT
from knowledge import SOPS, TEMPLATES, candidates
from procedure import TICKET_TYPES


def test_drafts_never_reach_the_model():
    sops, templates = candidates("move_in", "en")
    assert [s["id"] for s in sops] == ["CS-013"]      # not the draft CS-018
    assert [t["id"] for t in templates] == ["T-030"]  # not the draft T-032


def test_template_placeholders_match_declared_slots():
    for t in TEMPLATES.values():
        assert set(SLOT.findall(t["body"])) == set(t["slots"]), t["id"]


def test_every_template_points_to_an_existing_sop_of_its_type():
    for t in TEMPLATES.values():
        assert t["sop_id"] in SOPS, t["id"]
        assert t["ticket_type"] in SOPS[t["sop_id"]]["ticket_types"], t["id"]


def test_every_ticket_type_has_an_approved_sop():
    for ticket_type in TICKET_TYPES:
        sops, _ = candidates(ticket_type, "en")
        assert sops, ticket_type
