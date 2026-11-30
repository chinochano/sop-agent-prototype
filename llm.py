"""The only file that talks to the model.

All model calls go through `structured()` below, and the model name comes from
the CS_AGENT_MODEL environment variable. That is what makes the model
switchable: change one setting, and no other file changes.
"""
import json
import os

import anthropic
from dotenv import load_dotenv

load_dotenv()  # reads ANTHROPIC_API_KEY and CS_AGENT_MODEL from .env, if present

MODEL = os.environ.get("CS_AGENT_MODEL", "claude-haiku-5-5")
_client = anthropic.Anthropic()


class ModelError(Exception):
    """The model declined, or gave no usable answer. The ticket goes to a human."""


def structured(system: str, user: str, schema: dict, max_tokens: int = 8000) -> dict:
    """Ask the model one question and get back JSON that matches `schema`.

    Structured output means the model can only return the fields we define,
    never free prose. That is how code stays in control of what happens next.
    """
    response = _client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"format": {"type": "json_schema", "schema": schema}},
    )
    if response.stop_reason in ("refusal", "max_tokens"):
        raise ModelError(f"Model stopped early: {response.stop_reason}.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise ModelError("Model returned no answer.")
    return json.loads(text)
