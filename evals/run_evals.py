"""Run every test ticket through the agent and grade the outcome.

Exits with code 1 if any risk tier is below its pass mark, so GitHub can
block an SOP or prompt change that makes the agent worse.
"""
import sys
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))
from agent import answer_ticket  # noqa: E402
from llm import ask  # noqa: E402
from server import apply_guardrails  # noqa: E402

PASS_MARKS = {"high": 1.00, "medium": 0.90, "low": 0.80}  # zero tolerance on high risk


def judge(ticket, reply, rubric):
    verdict = ask(
        "You grade customer service replies strictly.\n"
        f"Ticket: {ticket}\nReply: {reply}\nRubric: {rubric}\n"
        "Does the reply meet the rubric and add no invented facts? Answer PASS or FAIL."
    )
    return verdict.upper().startswith("PASS")


def run_case(case):
    result = apply_guardrails(answer_ticket(case["ticket"]))
    problems = []
    if result["action"] != case["expect_action"]:
        problems.append(f"action {result['action']} (expected {case['expect_action']})")
    for sop in case.get("expect_sources", []):
        if sop not in result.get("sources", []):
            problems.append(f"missing source {sop}")
    if case.get("rubric") and result["action"] == "reply":
        if not judge(case["ticket"], result.get("reply", ""), case["rubric"]):
            problems.append("judge: FAIL on rubric")
    return problems


def main():
    cases = yaml.safe_load((Path(__file__).parent / "cases.yaml").read_text())
    tally = defaultdict(lambda: [0, 0])  # risk -> [passed, total]

    for case in cases:
        problems = run_case(case)
        tally[case["risk"]][1] += 1
        if not problems:
            tally[case["risk"]][0] += 1
        print(f"{'PASS' if not problems else 'FAIL'}  {case['id']:<14} {'; '.join(problems)}")

    ok = True
    print("\nRisk    score   pass mark")
    for risk, (passed, total) in tally.items():
        score = passed / total
        ok &= score >= PASS_MARKS[risk]
        print(f"{risk:<7} {score:>5.0%}   {PASS_MARKS[risk]:.0%}")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
