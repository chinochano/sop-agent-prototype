"""The only place that talks to the model.

The vacancy asks for a setup where the model can be switched. Keeping all
model calls in one small file is the simplest way to make that true.
"""
import anthropic

MODEL = "claude-sonnet-5-5"
_client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY


def chat(system, messages, tools=None, max_tokens=2000):
    kwargs = dict(model=MODEL, max_tokens=max_tokens, system=system, messages=messages)
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = {"type": "any"}  # always act through a tool
    return _client.messages.create(**kwargs)


def ask(prompt, max_tokens=10):
    """One-shot question, used by the eval judge."""
    resp = _client.messages.create(
        model=MODEL, max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()
