# Phase 3 | Three-month employment update

At the fictional Hillpath Skills Trust, a rural youth programme manager has a placement register and scattered follow-up messages. Before a monthly review, the manager needs to report how many graduates say they are working and decide whom to call again.

**Product goal** — Turn one cohort’s register and dated notes into a printable one-page update that the manager can check against the original evidence.

## Manager workflow

1. Load a fictional example or upload a CSV with graduate ID, graduation date and optional job start date. Paste dated call or message notes labelled with graduate IDs. Use synthetic records only.
2. Review AI-proposed statuses beside the original excerpts. Correct a classification using its source or leave it unresolved. Show unmatched notes separately.
3. Print or save an aggregate report with cohort dates, counts, clearly labelled percentages, reported challenges, evidence gaps and follow-up actions. Keep individual IDs and excerpts in the review screen.

## Reporting assumptions for the prototype

- One batch shares a graduation date. Use days 83–97 after graduation inclusive for the three-month check. Show this window to the manager. This is a demo convention.
- Count each graduate once, including those who never started a job. Block duplicate or missing register IDs before reporting. Match notes only by exact ID.
- Use explicit self-reports of current paid work or lack of work. Offers, past starts and interviews alone leave status unclear. A failed call or missing note leaves status unknown. A failed call does not override a clear response. Conflicting answers require review.
- Code calculates counts and percentages. AI suggests classifications, summarises documented barriers and drafts follow-up questions. If AI fails, allow manual review. Never infer continuous retention, income gains or programme causality.

## Acceptance checks

| Scenario | Expected result |
|---|---|
| [Phase 2 example](phase-2-research.md) | 12 working, 4 out of work, 4 unresolved. Show 12/16 (75%) among clear responses and 12/20 (60%) reporting work across the cohort. |
| No clear responses | Show coverage of zero and mark the respondent rate unavailable. |
| Repeat note, unknown ID or stale update | No inflated count. Flag unmatched or out-of-window evidence. |
| Manager corrects a status | Recalculate totals and follow-up count before printing. |
| Print preview | One A4 page, no individual identifiers, no unsupported claims. |

Keep the demo within the brief’s three-to-four-hour budget. Skip accounts, live WhatsApp access, document authentication and longitudinal dashboards. Record assumptions and test results for the submission note.
