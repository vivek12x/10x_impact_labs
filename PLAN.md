# Impact Analysis | Three-month employment report

**Project roadmap • Phases 1–9**
AI Changemaker Cohort 2 · Option 1 · Challenge 3 · Impact reporting

A programme manager needs a one-page answer to two questions. How many graduates reported paid work at the three-month check? Which responses need clarification before the team shares the report?

Hillpath Skills Trust is the fictional NGO in the Impact Analysis demo. Use synthetic records throughout. The proposed workflow combines a placement spreadsheet with pasted field updates. [Company research](phase-1-research.md), [niche comparison](phase-2-research.md) and [product scope](phase-3-product.md) explain the choices. The workflow and timing are assumptions pending user testing.

## Phase 1 — Company research · Complete

Review 10x Impact Labs’ programme, NGO partnerships and ChatMnE. Identify where staff need help judging evidence before drafting a report. [Research findings](phase-1-research.md)

## Phase 2 — Niche selection · Complete

Compare six reporting workflows against the assignment. Select rural youth employment follow-up and document the limits of the evidence. [Comparison and rationale](phase-2-research.md)

## Phase 3 — Product definition · Complete

Define the manager’s workflow, report scope and acceptance checks. Keep the demo to one cohort and one printable update. [Product requirements](phase-3-product.md)

## Phase 4 — Architecture · Complete

Set the data contract, local processing boundaries, AI review rules and metric definitions. [Architecture and data flow](phase-4-architecture.md)

## Phase 5 — Synthetic data and evaluation · Complete

Prepare 20 fictional records, dated field updates and a separate answer key. Check that duplicates and excluded notes cannot change the expected counts. [Sample guide and evaluation](phase-5-evaluation.md)

## Phase 6 — Interface design · Complete

Open the [interactive preview](phase-6-design.html) locally. Choose Review sample, add the fictional reply, select Out of work and preview the report. Coverage should rise from 80% to 85% while the share reporting work stays at 60%. The file inputs and AI states are illustrative. Only Y001 is editable. Chrome checks covered the correction, 375px screen width and one-page A4 output.

## Phase 7 — Implementation · Complete

Build in the following order. Pause after each approved step. Estimates exclude review pauses and model setup.

| Step | Minutes | Completion check |
|---|---:|---|
| 7.1 | 10 | Complete. Run `python3 server.py` and open [Impact Analysis](http://127.0.0.1:8000/). Run `python3 -m unittest test_server` to check access. |
| 7.2 | 15 | Build the three views and sample-loading path. |
| 7.3 | 15 | Parse CSV and notes with row-level feedback. |
| 7.4 | 20 | Implement eligibility, grouping and arithmetic with tests. |
| 7.5 | 20 | Test local AI on clear, ambiguous and conflicting notes. Confirm manual fallback. |
| 7.6 | 20 | Connect source review, corrections and unresolved cases. |
| 7.7 | 15 | Render the aggregate report from reviewed counts. |
| 7.8 | 10 | Print one A4 page with no review details. |
| 7.9 | 10 | Run the complete sample journey and fix integration issues. |

The [local app](README.md) supports sample and CSV input, source review, optional local AI and A4 printing. In a Chrome run, the model plus review rules matched all 20 sample status labels. This result covers one fictional batch. The browser check also exercised manual fallback, a new source selection, 375px layout and single-page printing.

## Phase 8 — Verification · Complete

[Results and limitations](phase-8-testing.md)

- Test quoted CSV fields, duplicate and blank IDs, mixed cohorts, invalid dates, empty input, leading zeroes and dates at days 82, 83, 97 and 98.
- Test repeated notes, conflicting updates, unknown IDs, a missed call after a clear answer, zero clear responses and a correction that changes the clear-response count. The cohort size must stay fixed.
- Reject invented source references. Test instruction-like notes, HTML text, malformed model responses and offline operation. Compare suggestions against the answer key before and after review. Record actual errors and time taken.
- Walk through by keyboard. Inspect the saved PDF for clipping, personal details, unsupported claims and page count. Omit excess themes with a visible summary count.

## Phase 9 — Submission materials · Complete

[Screen recording](submission/Impact-Analysis.mp4) · [One-page reflection](submission/Impact-Analysis-reflection.pdf) · [Example report](submission/sample-report.pdf)

The materials are ready for review. The external form has not been submitted.

- Record the sample flow, one corrected decision and the resulting report. Use the recording for submission to avoid exposing a local service. Keep the repository private. Include setup steps and limitations in the README.
- Keep the reflection to one page. Cover the problem, approach, decisions and assumptions, actual AI use and improvements with more time. Submit nothing externally without approval.

Outside scope are live messaging integrations, document authentication, user accounts, persistent case tracking and dashboards.

## Time budget

The original 220-minute estimate covers sample preparation (20), design (15), implementation (135), testing (30) and submission (20). The assignment suggests three to four hours overall. These are estimates, with research time excluded.

## WhatsApp extension

[Chat workflow and activation](WHATSAPP.md). Local preview and simulated webhook checks complete. Live Meta delivery pending configuration.
