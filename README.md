# Customer service agent — basic architecture sketch

A minimal, runnable version of the first agent in the vacancy: it answers
customer service tickets from approved SOPs, and it is tested with evals
before anything goes live.

## The pieces

```
  HubSpot (new ticket)
        │  webhook
        ▼
  server.py ──────────────► agent.py ─────────────► Claude (API)
  receives ticket,          the loop: model          decides which
  applies guardrails,       asks for tools,          tool to call,
  posts DRAFT back          code runs them           writes answer
        │                        │
        │                        ▼
        │                  knowledge.py
        │                  search / read SOPs
        │                  (only status: approved)
        │                        │
        │                        ▼
        │                  OS Core repo (sops/*.md)
        │                  → in production: Memory API
        ▼
  Human approves draft (phase 1)

  evals/run_evals.py  ← runs on every change (GitHub Actions)
  real past tickets + expected outcome, pass marks per risk level
```

## Files

| File | What it does |
|---|---|
| `sops/*.md` | Example SOPs with frontmatter (`id`, `status`, `risk`). Drafts are ignored. |
| `prompts/customer_service.md` | The agent's instructions. Plain Markdown, editable by non-coders. |
| `knowledge.py` | Loads approved SOPs and searches them. Stand-in for the Memory API. |
| `llm.py` | The only file that talks to the model, so the model can be switched. |
| `agent.py` | The agent loop with three tools: `search_sops`, `read_sop`, `submit_answer`. |
| `server.py` | Webhook for new tickets. Hard guardrails in code, then posts a draft. |
| `evals/cases.yaml` | Test tickets with the expected outcome. |
| `evals/run_evals.py` | Runs all cases, grades them, fails if a risk tier is below its pass mark. |
| `.github/workflows/evals.yml` | Runs the evals automatically when SOPs or prompts change. |

## Run it

```bash
pip install anthropic python-frontmatter pyyaml fastapi uvicorn
export ANTHROPIC_API_KEY=...

python agent.py "Hi, how do I cancel my unit?"   # try one ticket
python evals/run_evals.py                          # run the test set
uvicorn server:app --reload                        # start the webhook
```

## What changes in production

- `knowledge.py` calls the **Memory API** instead of reading local files,
  and search uses embeddings instead of keyword counting.
- `server.py` calls the **HubSpot API** to post an internal draft note,
  and sends high-risk cases to a **Slack** channel.
- Every run is **logged** (ticket, tools used, sources, answer) so failures
  can be traced and turned into new eval cases or SOP fixes.
- **Privacy (AVG/GDPR):** strip personal data before logging, keep data in
  the EU, and agree on retention.
- The eval set grows from 3 cases to 100–200 real, anonymised tickets,
  with expected answers approved by the customer service team.
