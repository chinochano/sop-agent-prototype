"""Step 2 · Decide procedure (code): how far is this ticket type in its rollout?"""
import yaml

from knowledge import ROOT

ROLLOUT = yaml.safe_load((ROOT / "rollout.yaml").read_text())
TICKET_TYPES = list(ROLLOUT)

ROUTE_BY_STAGE = {
    0: "human",            # always human
    1: "human",            # offline evals only
    2: "human",            # shadow: the agent runs, but a human answers
    3: "draft_review",     # a colleague reads the full message
    4: "template_review",  # a colleague checks template + slots
    5: "auto",             # sent without review
}


STAGE_NAMES = {0: "always human", 1: "offline evals only", 2: "shadow mode",
               3: "draft + approval", 4: "template + approval", 5: "automatic"}


def decide_procedure(ticket_type: str) -> dict:
    """Returns {stage, stage_name, route}. Unknown types get stage 0 (always human)."""
    stage = ROLLOUT.get(ticket_type, 0)
    return {"stage": stage, "stage_name": STAGE_NAMES[stage], "route": ROUTE_BY_STAGE[stage]}
