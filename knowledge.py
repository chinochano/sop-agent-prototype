"""Knowledge layer: the agent's only window onto OS Core.

Here it reads local Markdown files. In production, these two functions
would call the Memory API instead, e.g.:
    requests.get(f"{MEMORY_API}/sops/search", params={"q": query})
The agent code does not need to change when that happens.
"""
from pathlib import Path

import frontmatter

SOP_DIR = Path(__file__).parent / "sops"


def _load_approved():
    sops = {}
    for path in SOP_DIR.glob("*.md"):
        post = frontmatter.load(path)
        if post.get("status") != "approved":
            continue  # drafts and staging never reach the agent
        sops[post["id"]] = {
            "id": post["id"],
            "title": post["title"],
            "risk": post.get("risk", "medium"),
            "body": post.content,
        }
    return sops


SOPS = _load_approved()


def search_sops(query: str, k: int = 3):
    """Very simple keyword search. Production: embeddings / Memory API."""
    words = [w for w in query.lower().split() if len(w) > 2]
    scored = []
    for sop in SOPS.values():
        text = (sop["title"] + " " + sop["body"]).lower()
        score = sum(text.count(w) for w in words)
        if score:
            scored.append((score, sop))
    scored.sort(key=lambda pair: -pair[0])
    return [
        {"id": s["id"], "title": s["title"], "snippet": s["body"][:200]}
        for _, s in scored[:k]
    ]


def read_sop(sop_id: str):
    sop = SOPS.get(sop_id)
    return sop if sop else {"error": f"{sop_id} not found or not approved"}
