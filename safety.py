"""Step 4 · Safety check (code): never trust the model's choices blindly.

Pure code, no model. Any failure sends the ticket to a human, with reasons.
"""
from knowledge import SOPS, TEMPLATES

RISK_LEVELS = ["low", "medium", "high"]


def check_safety(ticket: dict, classification: dict, choice: dict,
                 sops: dict = SOPS, templates: dict = TEMPLATES) -> dict:
    """Returns {passed, reasons, effective_risk}."""
    reasons = []
    ticket_type = classification["ticket_type"]
    sop = sops.get(choice["sop_id"])
    template = templates.get(choice["template_id"])
    slots = choice["slots"]

    # 1. The cited SOP exists, is approved, and covers this ticket type.
    if sop is None:
        reasons.append(f"SOP {choice['sop_id']!r} does not exist.")
    else:
        if sop["status"] != "approved":
            reasons.append(f"SOP {sop['id']} is {sop['status']}, not approved.")
        if ticket_type not in sop["ticket_types"]:
            reasons.append(f"SOP {sop['id']} does not cover ticket type {ticket_type}.")

    # 2. The template exists, is approved, belongs to the cited SOP,
    #    and its type and language fit.
    if template is None:
        reasons.append(f"Template {choice['template_id']!r} does not exist.")
    else:
        if template["status"] != "approved":
            reasons.append(f"Template {template['id']} is {template['status']}, not approved.")
        if template["sop_id"] != choice["sop_id"]:
            reasons.append(f"Template {template['id']} belongs to {template['sop_id']}, "
                           f"not to the cited {choice['sop_id']}.")
        if sop is not None and template["ticket_type"] not in sop["ticket_types"]:
            reasons.append(f"Template type {template['ticket_type']} is not covered by {sop['id']}.")
        if template["language"] != classification["language"]:
            reasons.append(f"Template language {template['language']} does not match "
                           f"ticket language {classification['language']}.")

        # 3. All required slots are filled, with no extra slots.
        required = set(template["slots"])
        missing = sorted(required - slots.keys())
        extra = sorted(slots.keys() - required)
        empty = sorted(n for n, v in slots.items() if n in required and not v.strip())
        if missing:
            reasons.append(f"Missing slots: {', '.join(missing)}.")
        if extra:
            reasons.append(f"Extra slots: {', '.join(extra)}.")
        if empty:
            reasons.append(f"Empty slots: {', '.join(empty)}.")

    # 4. Provenance: every slot value comes from the cited SOP, word for word.
    #    The only exception is first_name, which comes from the ticket.
    for name, value in slots.items():
        if name == "first_name":
            if value != ticket.get("customer_first_name"):
                reasons.append("Slot first_name does not match the customer's first name.")
        elif sop is not None and value.strip() and value not in sop["body"]:
            reasons.append(f"Slot {name} = {value!r} does not appear in {sop['id']}.")

    # 5. Effective risk is the highest of the model's, the SOP's and the template's.
    risks = [classification["risk"]]
    risks += [sop["risk"]] if sop else []
    risks += [template["risk"]] if template else []
    effective_risk = max(risks, key=RISK_LEVELS.index)
    if effective_risk == "high":
        reasons.append("Effective risk is high.")

    # 6. The type from step 1 equals the template's type.
    if template is not None and template["ticket_type"] != ticket_type:
        reasons.append(f"Ticket was classified as {ticket_type}, "
                       f"but template {template['id']} is for {template['ticket_type']}.")

    return {"passed": not reasons, "reasons": reasons, "effective_risk": effective_risk}
