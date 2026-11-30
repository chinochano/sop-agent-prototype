# Customer service agent: prototype

Answers customer service tickets from approved SOPs. The model picks a template, code writes the message.

![Agent layer](docs/diagram-agent-layer.png)

## How it works

```
  ticket (server.py → agent.run_ticket)
     │
     ▼
  1 Classify            classify.py · classify()           AI    type, risk, in scope?, language
     │
     ▼
  2 Decide procedure    procedure.py · decide_procedure()  code  rollout.yaml → stage → route
     │
     ▼
  3 Answer              answer.py · answer()               AI    pick SOP + template, fill slots
     │                    └─ knowledge.py · candidates()          approved sops/ + templates/ only
     ▼
  4 Safety check        safety.py · check_safety()         code  ids, status, slots, risk
     │
     ▼
  5 Compose             compose.py · compose()             code  template + slots → message
     │
     ▼
  route: auto · template_review · draft_review · human      →  logs/runs.jsonl

  evals/run_evals.py: test tickets, exact-match grading, pass marks per risk tier
```

## Run it

```bash
pip install anthropic python-frontmatter pyyaml python-dotenv fastapi uvicorn pytest
cp .env.example .env    # add your ANTHROPIC_API_KEY

python agent.py "Hi, how do I cancel my unit?"
python evals/run_evals.py
```

## Latest evals

| Risk tier | Cases | Pass rate | Pass mark |
|---|---|---|---|
| high | 6 | 100% | 100% |
| medium | 11 | 100% | 98% |
| low | 11 | 100% | 95% |

Full report: [evals/results/latest.md](evals/results/latest.md)
