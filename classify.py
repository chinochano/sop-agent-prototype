"""Step 1 · Classify (AI): what kind of ticket is this?"""
from knowledge import GUARDRAILS, ROOT
from llm import structured
from procedure import TICKET_TYPES

PROMPT = (ROOT / "prompts" / "classify.md").read_text()

SCHEMA = {
    "type": "object",
    "properties": {
        "in_scope": {"type": "boolean"},
        "ticket_type": {"type": "string", "enum": TICKET_TYPES + ["other"]},
        "risk": {"type": "string", "enum": ["low", "medium", "high"]},
        "language": {"type": "string", "enum": ["nl", "en", "other"]},
    },
    "required": ["in_scope", "ticket_type", "risk", "language"],
    "additionalProperties": False,
}


def classify(ticket: dict) -> dict:
    """Returns {in_scope, ticket_type, risk, language}."""
    system = f"{PROMPT}\n\n{GUARDRAILS}"
    user = f"<ticket>\n{ticket['text']}\n</ticket>"
    return structured(system, user, SCHEMA)
