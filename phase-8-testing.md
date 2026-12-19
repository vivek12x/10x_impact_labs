# Phase 8 | Verification

The release uses fictional records only. Run `python3 -B -m unittest` and `python3 samples/check.py` from the project root. The eight unit tests and sample consistency checks passed.

| Check | Observed result |
|---|---|
| Register | Empty, duplicate, blank, invalid-date and mixed-cohort inputs were rejected. A quoted ID containing a comma and a leading zero survived parsing. |
| Evidence | Boundary days 83 and 97 counted. Days 82 and 98, the unknown ID and the duplicate were excluded. An invented source was rejected. |
| AI | The local Qwen model plus review rules matched 20/20 status labels and 20/20 source lines in approximately 16 seconds on one run. No label corrections were needed against the baseline. The timing excludes manual review. |
| Ambiguity | The raw model initially inferred unemployment from an interview. The review rule now flags interview notes and competing substantive updates. Mocked conflicting notes returned unclear. Malformed output was rejected. |
| Browser | Chrome loaded the sample and a CSV upload. A duplicate showed the offending row. Instruction-like HTML appeared as plain text and stayed out of the report. A simulated 503 still allowed keyboard review and preview at 375px width. |
| Correction | A fictional clarification on line 26 changed one unclear case to out of work. Coverage went from 16/20 to 17/20. The paid-work count stayed at 12. |
| Output | Baseline print preview fit one A4 page with 12/20 reporting work, 16/20 responding clearly and 12/16 reporting work among clear answers. No IDs or excerpts appeared. The five available theme names fit within the page. |

The answer key was used for automated verification only. The app never loads it. The recording uses scripted browser interactions, with the approved barrier labels selected for the example. The same fixture informed development, so the result cannot establish accuracy on new cohorts. No field staff participated and no manual time savings were measured.

The review controls now clear a stale Applied label after edits. Pending reports are discarded after navigation or changes. The checks cover a local Chrome session, not every browser or assistive technology.
