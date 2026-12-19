# Phase 5 | Sample cohort and evaluation

Hillpath Skills Trust is a fictional NGO supporting rural youth after vocational training. The January 2026 batch graduated on 1 January. The programme manager is preparing an April review using the inclusive 25 March–8 April window. All records and messages are invented.

## Demo inputs

Load [the register](samples/register.csv) and paste [the updates](samples/updates.txt) in their original order. Keep [the answer key](samples/expected.csv) out of the app and model inputs. Its source numbers count from line 1, including excluded lines. For unknown cases the cited line documents a contact attempt.

## Expected one-page update

**Three-month employment follow-up · 1 January 2026 cohort**

Of 20 graduates due, 16 provided clear responses (80% coverage). Twelve reported paid work and four reported being out of work. That is 75% working among clear responses and 60% of the full cohort reporting work. Employment across the entire cohort remains uncertain.

Notes mention night transport, rent and caregiving. These accounts do not establish how common the barriers are. The register records 15 starts. It cannot establish continuous employment.

**Next action** — Retry three unsuccessful contacts and clarify one graduate’s current work status before the next update.

## Review checks

| Evidence | Expected handling |
|---|---|
| Lines 1 and 25 | Exclude days 82 and 98. Both graduates remain unknown. |
| Lines 2 and 24 | Include days 83 and 97. |
| Lines 7 and 8 | Same message. Count one graduate. |
| Lines 9 and 21 | A missed call leaves the earlier clear response intact. |
| Line 13 | An interview does not establish current status. Ask whether the graduate currently has paid work. |
| Line 23 | Flag the unmatched ID. Keep the denominator at 20. |

Run each variation independently on a copy. Restore the original before the next check.

| Variation | Expected result |
|---|---|
| Append `2026-04-02 \| Y002 \| I have no paid work today.` using literal pipe separators | Conflict with line 16. Pending clarification, 11 working, 4 out of work and 5 unresolved. |
| Append `2026-04-03 \| Y001 \| I have no paid work today.` | Resolve the interview ambiguity. 12 working, 5 out of work and 3 unresolved. |
| Duplicate the first register row | Block reporting and identify the duplicate ID. |
| Remove all updates | 20 unknown, zero coverage and no respondent rate. |

## Evaluation protocol

Run `python3 samples/check.py` to check the baseline files. During Phase 8, compare manual review and AI-assisted review using the same data. Record time, correct statuses out of 20, unsupported claims and incorrect source references before and after correction. Accept the reviewed report when all counts match, every claim has support and the printed page contains no IDs or excerpts. This small fixture checks behaviour and cannot establish accuracy on other cohorts.
