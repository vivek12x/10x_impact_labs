# Hillpath Skills Trust | Three-month employment report

**Phase 4 • Architecture and delivery plan**
AI Changemaker Cohort 2 · Option 1 · Challenge 3 · Impact reporting

A programme manager needs a one-page answer to two questions. How many graduates reported paid work at the three-month check? Which responses need clarification before the team shares the report?

Hillpath is fictional. Use synthetic records throughout. The proposed workflow combines a placement spreadsheet with pasted field updates. [Company research](phase-1-research.md), [niche comparison](phase-2-research.md) and [product scope](phase-3-product.md) explain the choices. The workflow and timing are assumptions pending user testing.

## What the manager sees

1. **Load records.** Try a sample in one click or choose a CSV and paste dated updates. Show the cohort size, follow-up dates and any rows that need correction.
2. **Review evidence.** Show unresolved cases first. Place each proposed status beside its dated source, with controls to accept, correct or leave unresolved. Keep excluded updates visible with reasons.
3. **Print the update.** Preview the aggregate findings, gaps and next actions. An edit updates every count. Use the browser’s print dialog to save one A4 page as PDF.

## Architecture

Use one local Python process and a browser. The standard library handles CSV quoting, dates, HTTP and tests. Plain HTML, CSS and JavaScript handle review and printing. No database, hosted API key, build pipeline or paid hosting is needed for the recorded demo.

```mermaid
flowchart TD
    A[CSV and pasted updates] --> B[Python validation and exact ID matching]
    B --> C[Eligible notes grouped by graduate]
    B --> D[Excluded notes with reasons]
    C --> E[Optional local AI suggestions]
    C --> F[Browser evidence review]
    D --> F
    E --> F
    F --> G[Python counts and fixed report text]
    G --> H[Aggregate A4 preview and print]
    F -->|Edit decision| F
```

| Component | Responsibility |
|---|---|
| server.py | Bind to loopback only. Serve allowlisted assets and same-origin JSON requests. Reject unexpected origins, oversized bodies and invalid inputs. Keep request content out of logs. |
| report.py | Parse records, apply eligibility rules, validate reviewed decisions, compute metrics and produce aggregate findings. |
| index.html, app.js, styles.css | Hold the current batch in memory, present evidence as plain text and render accessible review controls and print layout. |
| samples/ and test_report.py | Store fictional inputs and independent expected counts. Use Python unittest for repeatable checks. |

### Data flow and trust boundaries

- **POST /prepare** accepts CSV text and notes. Return validated graduates, numbered source lines, the reporting window and exclusions. Return row-specific errors for an invalid register. Never silently drop a graduate.
- **POST /suggest** receives eligible note text with temporary source numbers. Use a fixed local Ollama endpoint if enabled. Ollama and a qwen3-coder:30b manifest were found on the development machine. Test suitability and latency before relying on it. Do not download a model or call a cloud service automatically.
- **POST /report** receives the original inputs and reviewed decisions. Recompute eligibility and validate each cited source against its graduate. Reject invalid status values and unsupported source references. Return aggregate data only. The browser keeps the review state, so no server session is needed.
- Changing inputs clears stale decisions and pending suggestions after warning about lost edits. Ignore late responses from earlier batches. A failed request preserves current inputs. Refreshing clears in-memory work. Explain this before review.

## Reporting contract

| Input | Rule |
|---|---|
| Register | UTF-8 CSV with graduate_id, graduation_date and optional job_start_date. Require at least one row, unique nonempty IDs and one shared graduation date. Validate calendar dates in YYYY-MM-DD format. |
| Notes | One line per update in the form YYYY-MM-DD followed by a pipe, graduate ID, another pipe and free text. Trim surrounding whitespace. Match IDs exactly, preserving case and leading zeroes. |
| Window | Graduation date plus 83 through 97 calendar days inclusive. Display both dates. This is a demo convention. |
| Exceptions | Flag malformed, unmatched and out-of-window notes. Collapse exact repeats while retaining their line numbers. Missing notes leave the graduate in the denominator. |

**Example input**

```csv
graduate_id,graduation_date,job_start_date
Y001,2026-01-01,2026-01-14
Y002,2026-01-01,
```

```text
2026-04-01 | Y001 | Left the first job. Interview tomorrow.
2026-04-02 | Y002 | I currently work for pay at a local shop.
```

Y001 needs clarification. Y002 reports paid work. A missing start date does not invalidate an explicit follow-up response.

### AI and human review

Treat notes as untrusted data. Ask the model for a proposed status, source numbers, a short barrier summary and a follow-up question per case. Give it no tools. Validate the response structure and references. Display the original excerpts from the input. Require human acceptance before counting a suggested status.

| Decision | Required evidence |
|---|---|
| Working | Explicit current paid work, including a changed employer. |
| Out of work | Explicitly reports no current paid work. |
| Unclear | Only an offer, interview, past job or unresolved conflicting answers. |
| Unknown | No usable response. A missed call does not cancel a clear answer. |

With conflicting reports, keep the case unclear until a reviewer can cite clarifying evidence. Allow unresolved cases in the final report and disclose their count. On model timeout, invalid output or unavailability, show manual review with the same sources. Never label manual results as AI-generated.

Only reviewer-approved, anonymised themes may appear in print. Keep questions, IDs, raw messages and individual follow-up actions on screen. Print aggregate next steps. Do not infer causes, continuous retention, income gains or programme impact from a snapshot.

### Arithmetic and output

Count each graduate once. Let N be all graduates, W working, O out of work and K = W + O. Require N = K + unclear + unknown. Always display counts alongside percentages.

| Measure | Calculation | Expected sample |
|---|---|---|
| Follow-up coverage | K / N | 16/20 = 80% |
| Working among clear responses | W / K, unavailable when K is zero | 12/16 = 75% |
| Share of the cohort reporting work | W / N | 12/20 = 60% |
| Follow-up needed | N − K | 4, comprising 3 unknown and 1 unclear |

Use the 20-person Phase 2 example as the single test fixture. The full cohort employment rate remains unknown while responses are missing. Never divide current workers by initial placements to estimate retention.

## Delivery sequence

Stop after each approved phase or implementation step. Commit completed work with short messages. The proposed remaining effort is 220 minutes, excluding review pauses and model provisioning.

| Phase | Minutes | Deliverable and completion check |
|---|---:|---|
| 1–4 | Complete | Research, niche, product scope and this plan. |
| 5 | 20 | Fictional register and call notes with an independently labelled answer key matching the table above. |
| 6 | 15 | Sketch input, evidence review and A4 preview. Check keyboard order, labels, contrast and text errors. |
| 7.1 | 10 | Start a loopback server and load the page. |
| 7.2 | 15 | Build the three views and sample-loading path. |
| 7.3 | 15 | Parse CSV and notes with row-level feedback. |
| 7.4 | 20 | Implement eligibility, grouping and arithmetic with tests. |
| 7.5 | 20 | Test local AI on clear, ambiguous and conflicting notes. Confirm manual fallback. |
| 7.6 | 20 | Connect source review, corrections and unresolved cases. |
| 7.7 | 15 | Render the aggregate report from reviewed counts. |
| 7.8 | 10 | Print one A4 page with no review details. |
| 7.9 | 10 | Run the complete sample journey and fix integration issues. |
| 8 | 30 | Run the checks below and record measured results and limitations. |
| 9 | 20 | Produce a short screen recording and one-page reflection. |

## Verification and submission

- Test quoted CSV fields, duplicate and blank IDs, mixed cohorts, invalid dates, empty input, leading zeroes and dates at days 82, 83, 97 and 98.
- Test repeated notes, conflicting updates, unknown IDs, a missed call after a clear answer, zero clear responses and a correction that changes the clear-response count. The cohort size must stay fixed.
- Reject invented source references. Test instruction-like notes, HTML text, malformed model responses and offline operation. Compare suggestions against the answer key before and after review. Record actual errors and time taken.
- Walk through by keyboard. Inspect the saved PDF for clipping, personal details, unsupported claims and page count. Omit excess themes with a visible summary count.
- Record the sample flow, one corrected decision and the resulting report. Use the recording for submission to avoid exposing a local service. Keep the repository private. Include setup steps and limitations in the README.
- Keep the reflection to one page. Cover the problem, approach, decisions and assumptions, actual AI use and improvements with more time. Submit nothing externally without approval.

Outside scope are live messaging integrations, document authentication, user accounts, persistent case tracking and dashboards.
