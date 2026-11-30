"""Webhook: the helpdesk calls this when a new ticket arrives.

    uvicorn server:app --reload

HubSpot and Slack are stubs here: they print instead of calling an API.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from agent import run_ticket

app = FastAPI()


class Ticket(BaseModel):
    id: str
    customer_first_name: str
    text: str


@app.post("/webhooks/ticket")
def new_ticket(ticket: Ticket):
    result = run_ticket(ticket.model_dump())
    result.pop("steps")  # the trace is in logs/runs.jsonl
    deliver(ticket.id, result)
    return result


def deliver(ticket_id: str, result: dict):
    route = result["route"]
    if route == "auto":
        hubspot_send_reply(ticket_id, result["message"])
    elif route in ("draft_review", "template_review"):
        hubspot_add_draft(ticket_id, result)
    else:
        hubspot_assign_to_team(ticket_id, result["reasons"])
        slack_notify(ticket_id, result["reasons"])


# --- STUBS: replace with real API calls in production -------------------------

def hubspot_send_reply(ticket_id, message):
    # STUB. Production: HubSpot Conversations API, send the reply.
    print(f"[STUB hubspot] send reply on {ticket_id}")


def hubspot_add_draft(ticket_id, result):
    # STUB. Production: add an internal note with the draft and a review task.
    # template_review shows "template + slots"; draft_review shows the full message.
    print(f"[STUB hubspot] draft for review on {ticket_id} ({result['route']}, {result['template_id']})")


def hubspot_assign_to_team(ticket_id, reasons):
    # STUB. Production: assign the ticket to the customer service queue.
    print(f"[STUB hubspot] assign {ticket_id} to a colleague: {reasons}")


def slack_notify(ticket_id, reasons):
    # STUB. Production: post to the customer service Slack channel.
    print(f"[STUB slack] {ticket_id} needs a human: {reasons}")
