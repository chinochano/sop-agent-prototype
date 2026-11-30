"""Step 3 · Answer (AI): pick an SOP and a template, and fill in the slots.

The model picks; it does not write. Code composes the message in step 5.
"""
from knowledge import GUARDRAILS, ROOT, candidates
from llm import structured

PROMPT = (ROOT / "prompts" / "answer.md").read_text()

SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["use_template", "escalate"]},
        "sop_id": {"type": "string"},
        "template_id": {"type": "string"},
        "slots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "value": {"type": "string"}},
                "required": ["name", "value"],
                "additionalProperties": False,
            },
        },
        "reason": {"type": "string"},
    },
    "required": ["decision", "sop_id", "template_id", "slots", "reason"],
    "additionalProperties": False,
}


def _sop_xml(sop):
    return f'<sop id="{sop["id"]}" title="{sop["title"]}">\n{sop["body"]}\n</sop>'


def _template_xml(t):
    return (f'<template id="{t["id"]}" sop_id="{t["sop_id"]}" slots="{", ".join(t["slots"])}">\n'
            f'{t["body"]}\n</template>')


def answer(ticket: dict, classification: dict) -> dict:
    """Returns {decision, sop_id, template_id, slots: {name: value}, reason}."""
    sops, templates = candidates(classification["ticket_type"], classification["language"])
    if not sops or not templates:
        return {"decision": "escalate", "sop_id": "", "template_id": "", "slots": {},
                "reason": "No approved template for this ticket type and language."}

    user = "\n\n".join([
        f"<ticket>\n{ticket['text']}\n</ticket>",
        f"<customer_first_name>{ticket['customer_first_name']}</customer_first_name>",
        "<sops>\n" + "\n".join(_sop_xml(s) for s in sops) + "\n</sops>",
        "<templates>\n" + "\n".join(_template_xml(t) for t in templates) + "\n</templates>",
    ])
    result = structured(f"{PROMPT}\n\n{GUARDRAILS}", user, SCHEMA)
    result["slots"] = {s["name"]: s["value"] for s in result["slots"]}
    return result
