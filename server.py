"""Webhook: HubSpot calls this when a new ticket arrives.

Phase 1 rule: the agent never sends anything to a customer directly.
It writes a draft, and a human approves it.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from agent import answer_ticket
from knowledge import SOPS

app = FastAPI()


class Ticket(BaseModel):
    id: str
    text: str


def apply_guardrails(result: dict) -> dict:
    """Rules enforced in code, not only in the prompt."""
    sources = result.get("sources", [])
    invalid = [s for s in sources if s not in SOPS]
    if result["action"] == "reply" and (not sources or invalid):
        return {**result, "action": "escalate",
                "reason": f"Reply without a valid approved source ({invalid or 'none'})."}
    return result


@app.post("/webhooks/ticket")
def new_ticket(ticket: Ticket):
    result = apply_guardrails(answer_ticket(ticket.text))
    needs_human = result["action"] == "escalate" or result["risk"] == "high"
    post_draft_to_helpdesk(ticket.id, result, needs_human)
    return result


def post_draft_to_helpdesk(ticket_id: str, result: dict, needs_human: bool):
    # Production: HubSpot API → add an internal note / draft reply on the ticket.
    # If needs_human: also post to a Slack channel for the CS team.
    print(f"[ticket {ticket_id}] needs_human={needs_human}\n{result}")
