"""Step 5 · Compose (code): fill in the approved template. No model involved."""
import re

# Matches {slot_name} placeholders in a template body.
SLOT = re.compile(r"\{(\w+)\}")


def fill(body: str, slots: dict) -> str:
    return SLOT.sub(lambda m: slots[m.group(1)], body)


def compose(route: str, template: dict, slots: dict) -> dict:
    return {
        "route": route,
        "message": fill(template["body"], slots),
        "template_id": template["id"],
        "sop_id": template["sop_id"],
        "reasons": [],
    }
