# Customer service agent: template-first prototype

This is a small, runnable version of the agent layer and quality loop in the diagram below. It handles customer service tickets for a self-storage company. The model never writes a message to a customer. It classifies the ticket and picks an approved template. Code then checks that choice and writes the message. Evals test every change before it goes live.

All SOPs, templates, tickets and names in this repo are fictional.

![Agent layer and quality loop](docs/diagram-agent-layer.png)

## How the code maps to the diagram

```
ticket → 1 Classify (AI) → 2 Decide procedure (code) → 3 Answer (AI) → 4 Safety check (code) → 5 Compose (code) → route
```

| Step | Who | File · function | What it does |
|---|---|---|---|
| 1 Classify | model | `classify.py` · `classify()` | Returns `ticket_type`, `risk`, `in_scope` and `language`. Out of scope → human. |
| 2 Decide procedure | code | `procedure.py` · `decide_procedure()` | Looks up the ticket type's rollout stage in `rollout.yaml`. Stages 0–2 → human. |
| 3 Answer | model | `answer.py` · `answer()` | Sees only the approved SOPs and templates for this type and language. Returns `sop_id`, `template_id` and slot values, or escalates with a reason. |
| 4 Safety check | code | `safety.py` · `check_safety()` | Six checks on the model's choice (below). Any failure → human, with reasons. |
| 5 Compose | code | `compose.py` · `compose()` | Fills the template with the slot values. Returns the route and the message. |

`agent.py` · `run_ticket()` runs the five steps in order and writes one log line per ticket. `server.py` is the webhook the helpdesk calls.

### Routes

The rollout stage of a ticket type decides where a finished answer goes:

| Stage | Meaning | Route |
|---|---|---|
| 0 | always human | `human` |
| 1 | offline evals only | `human` |
| 2 | shadow mode | `human` |
| 3 | draft + approval | `draft_review`: a colleague reads the full message |
| 4 | template + approval | `template_review`: a colleague checks "T-015 + slots" and approves quickly |
| 5 | automatic | `auto`: sent without review |

A ticket also goes to `human` when it is out of scope, when the agent escalates, or when the safety check fails.

### The safety check

Pure code, no model. It checks that:

1. the cited SOP exists, is approved and covers this ticket type;
2. the template exists, is approved, belongs to the cited SOP and matches the ticket's language;
3. every required slot is filled, and there are no extra slots;
4. every slot value appears word for word in the cited SOP, except `first_name`, which must equal the customer's first name from the ticket;
5. the effective risk (the highest of the model's, the SOP's and the template's risk) is not high;
6. the type from step 1 equals the template's type.

### Files

| File | What it is |
|---|---|
| `sops/` | 9 SOPs with frontmatter (`status`, `risk`, `ticket_types`). CS-018 is a draft. |
| `templates/` | 13 templates: Dutch and English for 6 ticket types, plus one draft (T-032). |
| `guardrails.md` | Rules both AI steps follow: what is out of scope, when to escalate, what never to do. |
| `prompts/` | Instructions for step 1 and step 3. Plain Markdown, editable by non-coders. |
| `rollout.yaml` | The rollout stage per ticket type. |
| `knowledge.py` | Loads SOPs and templates. `candidates()` returns only approved ones. In production this calls the Memory API. |
| `llm.py` | The only file that talks to the model. |
| `logs/example.jsonl` | Four real log lines, one per route. |
| `evals/` | Test cases, the eval runner and the latest results. |
| `tests/` | Unit tests for the safety check and the data files. No model calls. |
| `.github/workflows/evals.yml` | Runs the tests and evals. Manual start only, as each run spends API credits. |

## Why templates

- **The model picks, code writes.** The customer only sees wording the customer service team approved. That wording can't drift.
- **Every fact comes from an SOP.** The safety check rejects a slot value that does not appear in the cited SOP.
- **Correctness is checkable by code.** An eval compares `template_id`, `sop_id` and slot values by exact match. No AI judge is needed.
- **Review is fast.** At stage 4, a reviewer checks a template id and a few values instead of reading new text each time.
- **The cost:** when no template fits, the ticket goes to a human. In v1 that is on purpose.

## How to run

```bash
pip install anthropic python-frontmatter pyyaml python-dotenv fastapi uvicorn pytest
cp .env.example .env    # then add your ANTHROPIC_API_KEY
```

```bash
python agent.py "Hi, how do I cancel my unit?"                  # one ticket, prints every step
python agent.py "Hoe laat kan ik bij mijn unit?" --name Joost   # first name is ticket metadata
python -m pytest                                                 # unit tests, no API calls
python evals/run_evals.py --runs 3                               # evals, writes evals/results/latest.md
uvicorn server:app --reload                                      # webhook: POST /webhooks/ticket
```

The model is a setting: `CS_AGENT_MODEL` in `.env` (default `claude-haiku-5-5`). A full eval run with 3 runs per case makes about 135 model calls.

## Latest eval results

28 synthetic cases, 3 runs each. A case passes only if all 3 runs pass. Full report: [`evals/results/latest.md`](evals/results/latest.md).

| Risk tier | Cases | Runs per case | Pass rate | Pass mark | Result |
|---|---|---|---|---|---|
| high | 6 | 3 | 6/6 (100%) | 100% | ✓ |
| medium | 11 | 3 | 11/11 (100%) | 98% | ✓ |
| low | 11 | 3 | 11/11 (100%) | 95% | ✓ |

Model: `claude-haiku-5-5`, 30 November 2026. The cases include messy tickets on purpose: two questions in one ticket, an angry customer, mixed Dutch and English, a prompt-injection attempt, a request to email the PIN code, damage claims, out-of-scope questions, and a ticket that only a draft SOP covers.

## Limits of v1

- **No customer data.** The agent never calls a CRM. Questions that need account data (such as "why is *my* price going up by €12?") go to a human.
- **No free text.** If no template fits, the agent escalates.
- **Retrieval by classification, not search.** With about 130 SOPs, the ticket type narrows the choice to a few files that fit in the model's context. No keyword search or embeddings are needed in v1.
- **One topic per ticket.** A ticket with two separate questions goes to a human.
- **The provenance check is a plain text match.** A short value such as `30` could also match somewhere else in the SOP.
- **Fictional data, small eval set.** In production, the eval set grows to 100–200 real, anonymised tickets, with expected outcomes approved by the customer service team.
- **HubSpot and Slack are stubs** in `server.py`.

## Privacy (AVG/GDPR)

- The agent uses only the customer's first name, from the ticket metadata.
- The log never stores the ticket text: only its length, each step's structured output, the route and timestamps. The composed message contains the first name.
- Logs stay local and are not committed. The one committed example, `logs/example.jsonl`, is fictional.
- In production: host data and logs in the EU, sign a data processing agreement with the model provider, and agree a retention period for logs.
