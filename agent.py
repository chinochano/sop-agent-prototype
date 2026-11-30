"""The pipeline: ticket → classify → decide procedure → answer → safety check → compose → route.

    python agent.py "Hi, how do I cancel my unit?"
    python agent.py "Hoe laat kan ik bij mijn unit?" --name Joost
"""
import argparse
import json
from datetime import datetime, timezone

from answer import answer
from classify import classify
from compose import compose
from knowledge import ROOT, TEMPLATES
from llm import MODEL, ModelError
from procedure import decide_procedure
from safety import check_safety

LOG_FILE = ROOT / "logs" / "runs.jsonl"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _to_human(reasons):
    return {"route": "human", "message": None, "template_id": None, "sop_id": None,
            "reasons": reasons}


def run_ticket(ticket: dict, log: bool = True, verbose: bool = False) -> dict:
    """Runs one ticket through all five steps. Returns the result plus a step trace."""
    steps = {}

    def step(name, input_summary, output):
        steps[name] = {"at": _now(), "input": input_summary, "output": output}
        if verbose:
            print(f"\n{name}\n  {json.dumps(output, ensure_ascii=False)}")

    started_at = _now()
    result = _run_steps(ticket, step)
    record = {
        "ticket_id": ticket.get("id"),
        "model": MODEL,
        "started_at": started_at,
        "finished_at": _now(),
        "route": result["route"],
        "result": result,
        "steps": steps,
    }
    if log:
        LOG_FILE.parent.mkdir(exist_ok=True)
        with LOG_FILE.open("a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {**result, "steps": steps}


def _run_steps(ticket, step):
    # The log never stores the ticket text: only its length, so no personal data leaks in.
    try:
        # 1 Classify (AI)
        c = classify(ticket)
        step("1 classify", {"text_chars": len(ticket["text"])}, c)
        if not c["in_scope"]:
            return _to_human(["Out of scope."])

        # 2 Decide procedure (code)
        procedure = decide_procedure(c["ticket_type"])
        step("2 decide_procedure", {"ticket_type": c["ticket_type"]}, procedure)
        if procedure["route"] == "human":
            return _to_human([f"{c['ticket_type']} is at stage {procedure['stage']} "
                               f"({procedure['stage_name']}): the agent does not answer it yet."])

        # 3 Answer (AI)
        choice = answer(ticket, c)
        step("3 answer", {"ticket_type": c["ticket_type"], "language": c["language"]}, choice)
        if choice["decision"] == "escalate":
            return _to_human([f"Agent escalated: {choice['reason']}"])

        # 4 Safety check (code)
        safety = check_safety(ticket, c, choice)
        step("4 safety_check", {"sop_id": choice["sop_id"], "template_id": choice["template_id"]}, safety)
        if not safety["passed"]:
            return _to_human(safety["reasons"])

        # 5 Compose (code)
        result = compose(procedure["route"], TEMPLATES[choice["template_id"]], choice["slots"])
        step("5 compose", {"template_id": choice["template_id"]}, {"message_chars": len(result["message"])})
        return result

    except ModelError as e:
        return _to_human([str(e)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one ticket through the agent.")
    parser.add_argument("text", help="the ticket text")
    parser.add_argument("--name", default="Anna", help="customer first name (ticket metadata)")
    args = parser.parse_args()

    ticket = {"id": "cli", "customer_first_name": args.name, "text": args.text}
    result = run_ticket(ticket, verbose=True)

    print(f"\nROUTE: {result['route']}")
    if result["message"]:
        print(f"TEMPLATE: {result['template_id']}   SOP: {result['sop_id']}\n")
        print(result["message"])
    for reason in result["reasons"]:
        print(f"  - {reason}")
