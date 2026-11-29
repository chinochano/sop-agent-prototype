"""The agent: a loop between the model and a few tools."""
import json
import sys
from pathlib import Path

from knowledge import read_sop, search_sops
from llm import chat

SYSTEM = (Path(__file__).parent / "prompts" / "customer_service.md").read_text()

TOOLS = [
    {
        "name": "search_sops",
        "description": "Search approved SOPs. Returns a list of {id, title, snippet}.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "read_sop",
        "description": "Read the full text of one approved SOP by its id.",
        "input_schema": {
            "type": "object",
            "properties": {"sop_id": {"type": "string"}},
            "required": ["sop_id"],
        },
    },
    {
        "name": "submit_answer",
        "description": "Finish the ticket. Call exactly once.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["reply", "escalate"]},
                "reply": {"type": "string", "description": "Text for the customer (empty if escalating)."},
                "sources": {"type": "array", "items": {"type": "string"}, "description": "SOP ids used."},
                "risk": {"type": "string", "enum": ["high", "medium", "low"]},
                "reason": {"type": "string", "description": "Short internal note for the human reviewer."},
            },
            "required": ["action", "sources", "risk", "reason"],
        },
    },
]

TOOL_FUNCTIONS = {
    "search_sops": lambda a: search_sops(a["query"]),
    "read_sop": lambda a: read_sop(a["sop_id"]),
}


def answer_ticket(ticket_text: str, max_steps: int = 8, trace: bool = False) -> dict:
    messages = [{"role": "user", "content": f"<ticket>\n{ticket_text}\n</ticket>"}]

    for _ in range(max_steps):
        resp = chat(SYSTEM, messages, tools=TOOLS)
        messages.append({"role": "assistant", "content": resp.content})

        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            if trace:
                print(f"  → {block.name}({json.dumps(block.input)})")
            if block.name == "submit_answer":
                return block.input  # the agent is done
            output = TOOL_FUNCTIONS[block.name](block.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(output),
            })

        messages.append({"role": "user", "content": tool_results})

    # Safety net: never leave a ticket hanging
    return {"action": "escalate", "reply": "", "sources": [], "risk": "high",
            "reason": "Agent did not finish within the step limit."}


if __name__ == "__main__":
    ticket = " ".join(sys.argv[1:]) or "Hoe laat kan ik bij mijn unit?"
    print(json.dumps(answer_ticket(ticket, trace=True), indent=2, ensure_ascii=False))
