# Phase 2 | Which impact report should we build?

**Recommendation for review** — A one-page, three-month employment update for a rural youth skilling NGO. A programme manager needs to know how many graduates reported working at follow-up, whose status remains unclear and which calls to prioritise before sharing the update.

## Why this workflow

- [10x Impact Labs’ Odisha evaluation](https://10ximpact.in/work) combined livelihood measures with interviews for a youth programme. That makes this a close fit with the organisation’s work. The proposed prototype covers only one follow-up report.
- [Pratham Skilling](https://www.prathamskilling.org/insights) describes quarterly calls about employment, difficulties and support needs. This gives us a real reporting interval and a reason to read the notes alongside the register.
- [India’s Comptroller and Auditor General, Odisha audit, section 2.2](https://cag.gov.in/webroot/uploads/download_audit_report/2019/Para%202.2%20Implementation%20of%20Deen%20Dayal%20Upadhyaya%20Grameen%20Kaushalya-0615eba3b29d333.35528712.pdf#page=21) documented weaknesses in placement verification in a specific government scheme. The finding concerns that audit. It gives no estimate of errors at other NGOs. A tool can show where a claim came from without authenticating the underlying evidence.

A register plus pasted call summaries or WhatsApp updates is a design assumption drawn from the challenge. Pratham documents calls. Its public account does not establish that staff reconcile those particular file formats.

## Comparison

Scores are my judgements of fit for a three-to-four-hour prototype. Each criterion ranges from 1 (weak) to 5 (strong). The total is the sum of each score multiplied by its percentage weight and divided by five. Severity reflects the consequence of a misleading claim, with greater weight given to documented reporting problems. Data means ease of creating credible fictional examples.

| Niche | 10x fit 20% | Severity 20% | AI use 15% | Distinctiveness 15% | Feasibility 15% | Data 10% | Demo 5% | Total /100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Youth employment | 5 | 5 | 5 | 4 | 5 | 5 | 5 | 97 |
| Tree survival | 5 | 4 | 4 | 5 | 4 | 4 | 5 | 88 |
| Referral follow-up | 4 | 5 | 4 | 4 | 3 | 4 | 5 | 82 |
| Foundational literacy | 5 | 4 | 3 | 2 | 5 | 5 | 5 | 81 |
| Volunteer-led education | 4 | 4 | 3 | 3 | 5 | 5 | 4 | 79 |
| Women’s economic agency | 4 | 4 | 5 | 4 | 2 | 3 | 4 | 75 |

### What drove the ranking

| Alternative | Evidence and decision |
|---|---|
| Tree survival | [Farmers for Forests](https://www.farmersforforests.org/our-technology/) tracks survival and growth. A field note about replanting could change how staff interpret counts. The strongest fallback, though original trees, replacements and unvisited plots require careful matching. |
| Referral follow-up | [An Indian eye-care study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12200678/) investigates barriers to completing referrals. Unconfirmed visits matter, but sensitive notes and care terminology complicate a short demo. |
| Foundational literacy | [ASER](https://asercentre.org/aser-survey/) separately measures enrolment and learning. A clear demo, though the brief already uses reading examples and comparable tests carry more weight than AI interpretation. |
| Volunteer-led education | [Bhumi’s project brief](https://www.datachangemakers.org/event-details/bhumi) documents incomplete volunteer data. Hours can be reconciled easily, but establishing learning outcomes needs separate evidence. |
| Women’s economic agency | [World Bank research](https://www.worldbank.org/en/news/feature/2023/03/16/learning-about-women-s-groups-the-evidence-from-south-asia) distinguishes savings, participation and income. Inferring control over earnings from brief messages risks misrepresenting participants. |

The winner depends on whether staff actually receive useful free-text updates. If their records are entirely structured, reducing AI use from 5 to 2 removes the nine-point lead. Revisit tree survival in that case.

## Existing tools and the proposed contribution

| Existing approach | What it covers | Implication |
|---|---|---|
| [ChatMnE](https://chatmne.ai/) | Spreadsheet analysis and report drafting | A generic summary already has a close equivalent. |
| [Sopact](https://www.sopact.com/use-case/portfolio-analytics-for-impact) | Qualitative evidence alongside numerical patterns | Linking quotes and figures alone offers limited differentiation. |
| [CommCare](https://commcare.dimagi.com/case-management/) | Longitudinal case records and offline field workflows | Keep an existing register and avoid building a case management system. |
| [Koita Foundation and RightWalk](https://www.koitafoundation.org/NGOTransformation) | A skilling platform spanning enrolment through placements | Focus the demo on what can be reported after placement. |

The proposed contribution is a specific review step. Show the sentence a manager can safely publish, the record behind it and the question that would resolve uncertainty. This comparison uses published descriptions. It does not establish that competitors lack this capability.

## A fictional example of the report

> **Three-month follow-up**
> Of 20 graduates due for follow-up, 16 gave a clear answer. Twelve reported working and four reported being out of work. Three could not be reached. One sent a message saying “I left the first job and have an interview tomorrow.” Current employment remains unclear for these four graduates.
>
> **What we can say**
> 12 of 16 graduates with a clear status (75%) reported working. That accounts for 12 of all 20 graduates due (60%). The employment rate for the full group remains unknown.
>
> **Next action**
> Retry the three unanswered calls. Ask the fourth graduate whether they currently have paid work.

The register might show 15 initial job starts. Those 15 and the 12 people reporting work at follow-up could be different groups. Dividing 12 by 15 would give an unsupported retention rate. Continuous employment requires evidence covering the interval.

AI could identify ambiguous wording and propose a follow-up question with the source excerpt. A person reviews uncertain matches. Code counts unique graduates and checks the totals. A useful baseline is a spreadsheet filter and manual reading of the same notes. Compare both approaches on missed ambiguities, unsupported statements and time to an accurate update.

## Decision for Phase 3

Confirm the niche before defining the fictional NGO and report rules. The most important unknowns are whether notes reliably identify graduates, how staff define the follow-up window and what evidence they accept for employment. No interviews, live software tests or real participant records were used.
