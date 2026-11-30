"""Knowledge layer: SOPs and templates from OS Core.

Here they are local Markdown files with frontmatter. In production, these
functions would call the Memory API instead. The rest of the code does not
need to change when that happens.
"""
from pathlib import Path

import frontmatter

ROOT = Path(__file__).parent


def _load(folder: str) -> dict:
    items = {}
    for path in sorted((ROOT / folder).glob("*.md")):
        post = frontmatter.load(path)
        items[post["id"]] = {**post.metadata, "body": post.content.strip()}
    return items


# Every status is loaded, so the safety check can recognise a draft and reject it.
# The model only ever sees what candidates() returns.
SOPS = _load("sops")
TEMPLATES = _load("templates")
GUARDRAILS = (ROOT / "guardrails.md").read_text()


def candidates(ticket_type: str, language: str) -> tuple[list, list]:
    """Approved SOPs and templates for one ticket type and language.

    This is the retrieval step. With about 130 SOPs, the ticket type narrows
    the choice to a few files that fit in the model's context, so v1 needs no
    search index or embeddings. Drafts never leave this function.
    """
    sops = [s for s in SOPS.values()
            if s["status"] == "approved" and ticket_type in s["ticket_types"]]
    templates = [t for t in TEMPLATES.values()
                 if t["status"] == "approved"
                 and t["ticket_type"] == ticket_type
                 and t["language"] == language]
    return sops, templates
