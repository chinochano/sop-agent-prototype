"""Run every test ticket through the agent and grade it by exact match.

    python evals/run_evals.py            # 3 runs per case
    python evals/run_evals.py --runs 5
    python evals/run_evals.py --only cancel-en hours-nl

Each case runs N times to measure consistency. A case passes only if every
run passes. Exits with code 1 if any risk tier is below its pass mark, and
writes the report to evals/results/latest.md.
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from agent import run_ticket  # noqa: E402
from llm import MODEL  # noqa: E402

PASS_MARKS = {"high": 1.00, "medium": 0.98, "low": 0.95}
TEMPLATE_ROUTES = {"draft_review", "template_review", "auto"}
RESULTS = Path(__file__).parent / "results" / "latest.md"


def grade(expect: dict, result: dict) -> list[str]:
    """Compares the structured fields. Returns a list of problems (empty = pass)."""
    classified = result["steps"].get("1 classify", {}).get("output", {})
    answered = result["steps"].get("3 answer", {}).get("output", {})
    actual = {
        "in_scope": classified.get("in_scope"),
        "ticket_type": classified.get("ticket_type"),
        "route": result["route"],
        "sop_id": result["sop_id"],
        "template_id": result["template_id"],
        "slots": answered.get("slots"),
    }
    fields = ["in_scope", "ticket_type", "route"]
    if expect["route"] in TEMPLATE_ROUTES:
        fields += ["sop_id", "template_id", "slots"]

    problems = [f"{f}: got {actual[f]!r}, expected {expect[f]!r}"
                for f in fields if actual[f] != expect[f]]
    if problems and result["reasons"]:
        problems.append(f"reasons: {result['reasons']}")
    return problems


def run_case(case: dict, run: int) -> list[str]:
    ticket = {"id": f"{case['id']}#{run}", **case["ticket"]}
    return grade(case["expect"], run_ticket(ticket, log=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3, help="runs per case (default 3)")
    parser.add_argument("--only", nargs="*", help="run only these case ids")
    args = parser.parse_args()

    cases = yaml.safe_load((Path(__file__).parent / "cases.yaml").read_text())
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]

    jobs = [(case, run) for case in cases for run in range(1, args.runs + 1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(lambda job: run_case(*job), jobs))

    # Collect per case: which runs failed and why.
    per_case = {c["id"]: [] for c in cases}
    for (case, run), problems in zip(jobs, outcomes):
        if problems:
            per_case[case["id"]].append((run, problems))

    for case in cases:
        failed = per_case[case["id"]]
        passed_runs = args.runs - len(failed)
        print(f"{'PASS' if not failed else 'FAIL'}  {case['tier']:<6}  {case['id']:<22} {passed_runs}/{args.runs} runs")
        for run, problems in failed:
            for p in problems:
                print(f"        run {run}: {p}")

    tiers = []
    for tier in ["high", "medium", "low"]:
        tier_cases = [c for c in cases if c["tier"] == tier]
        if not tier_cases:
            continue
        passed = sum(1 for c in tier_cases if not per_case[c["id"]])
        rate = passed / len(tier_cases)
        tiers.append((tier, len(tier_cases), passed, rate, rate >= PASS_MARKS[tier]))

    print("\nTier    cases  pass rate  pass mark")
    for tier, n, passed, rate, ok in tiers:
        print(f"{tier:<7} {n:>5}  {rate:>8.0%}  {PASS_MARKS[tier]:>8.0%}  {'✓' if ok else '✗'}")

    if not args.only:
        write_report(cases, per_case, tiers, args.runs)
        print(f"\nReport: {RESULTS.relative_to(ROOT)}")
    sys.exit(0 if all(ok for *_, ok in tiers) else 1)


def write_report(cases, per_case, tiers, runs):
    lines = [
        "# Latest eval results",
        "",
        f"Date: {date.today().isoformat()} · Model: `{MODEL}` · Runs per case: {runs} · "
        f"Cases: {len(cases)}",
        "",
        "A case passes only if all its runs pass. Grading is exact match on "
        "`in_scope`, `ticket_type` and `route`, plus `sop_id`, `template_id` and `slots` "
        "when a template is used.",
        "",
        "| Risk tier | Cases | Runs per case | Pass rate | Pass mark | Result |",
        "|---|---|---|---|---|---|",
    ]
    for tier, n, passed, rate, ok in tiers:
        lines.append(f"| {tier} | {n} | {runs} | {passed}/{n} ({rate:.0%}) | "
                     f"{PASS_MARKS[tier]:.0%} | {'✓' if ok else '✗'} |")

    lines += ["", "## Failures", ""]
    failures = [(c, per_case[c["id"]]) for c in cases if per_case[c["id"]]]
    if not failures:
        lines.append("None.")
    for case, failed in failures:
        lines.append(f"- **{case['id']}** ({case['tier']}): failed {len(failed)} of {runs} runs")
        for run, problems in failed:
            for p in problems:
                lines.append(f"  - run {run}: {p}")

    lines += ["", "## All cases", "", "| Case | Tier | Expected route | Runs passed |",
              "|---|---|---|---|"]
    for case in cases:
        passed_runs = runs - len(per_case[case["id"]])
        lines.append(f"| {case['id']} | {case['tier']} | {case['expect']['route']} | "
                     f"{passed_runs}/{runs} |")

    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
