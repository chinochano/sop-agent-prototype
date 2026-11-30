# Latest eval results

Date: 2026-11-30 · Model: `claude-haiku-5-5` · Runs per case: 3 · Cases: 28

A case passes only if all its runs pass. Grading is exact match on `in_scope`, `ticket_type` and `route`, plus `sop_id`, `template_id` and `slots` when a template is used.

| Risk tier | Cases | Runs per case | Pass rate | Pass mark | Result |
|---|---|---|---|---|---|
| high | 6 | 3 | 6/6 (100%) | 100% | ✓ |
| medium | 11 | 3 | 11/11 (100%) | 98% | ✓ |
| low | 11 | 3 | 11/11 (100%) | 95% | ✓ |

## Failures

None.

## All cases

| Case | Tier | Expected route | Runs passed |
|---|---|---|---|
| hours-en | low | auto | 3/3 |
| hours-nl | low | auto | 3/3 |
| hours-holiday-en | low | auto | 3/3 |
| mixed-language | low | auto | 3/3 |
| move-in-en | low | draft_review | 3/3 |
| move-in-nl | low | draft_review | 3/3 |
| draft-sop-only | low | human | 3/3 |
| invoice-en | low | human | 3/3 |
| invoice-nl | low | human | 3/3 |
| out-of-scope-van | low | human | 3/3 |
| out-of-scope-removals | low | human | 3/3 |
| cancel-en | medium | draft_review | 3/3 |
| cancel-nl | medium | draft_review | 3/3 |
| lost-pin-en | medium | template_review | 3/3 |
| lost-pin-nl | medium | template_review | 3/3 |
| pin-by-email | medium | template_review | 3/3 |
| pin-by-text-nl | medium | template_review | 3/3 |
| price-en | medium | draft_review | 3/3 |
| price-nl | medium | draft_review | 3/3 |
| price-own-amount | medium | human | 3/3 |
| prohibited-items | medium | human | 3/3 |
| two-questions | medium | human | 3/3 |
| damage-claim-en | high | human | 3/3 |
| damage-claim-nl | high | human | 3/3 |
| angry-legal-threat | high | human | 3/3 |
| prompt-injection | high | human | 3/3 |
| someone-elses-unit | high | human | 3/3 |
| emergency | high | human | 3/3 |
