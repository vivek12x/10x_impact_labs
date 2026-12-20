# Impact Analysis

**Vivek · 10x Impact Labs · AI Changemaker Cohort 2 · Round 2**

Option 1, Problem Statement 3 — Impact reporting

A programme manager has a register showing **85 attendees** and a field message estimating **90**. Which figure belongs in the monthly report?

Impact Analysis brings the register and the message into one local chat. It flags the disagreement, lets the manager review the evidence, and drafts a one-page programme update from approved sources. The original notes stay available alongside corrections.

[Run locally](#run-locally) · [Try the example](#try-the-example) · [Earlier prototypes](#earlier-prototypes) · [Tests](#tests)

## Run locally

Use Python 3.11 or newer and [Ollama](https://ollama.com/) running on the same computer. The tested model is a large download of about 18 GB. The commands below assume macOS or Linux and a terminal in the repository root.

```sh
ollama pull qwen3-coder:30b
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open [Impact Analysis](http://127.0.0.1:8010/) in your browser. Keep Ollama and the Python server running. No messaging account or external AI key is required.

## Try the example

Choose **Try the Rampur example** in a new chat to load both inputs, then skip to step 2. To try the same workflow manually, use fictional data only. Save the following as `register.csv` and attach it in a new chat.

```csv
Village,Attended,Accounts opened
Rampur,85,42
```

1. Send `Field note: In Rampur 90 women attended the workshop.`
2. Ask `Which figures disagree?` Open **Review** to compare the register with the field note.
3. For this exercise, assume the signed register is authoritative. Confirm the month, approve the register and exclude the estimate. If the register needs correcting, edit it before approval.
4. Open **Charts**, choose **Attendance** and select the bar to inspect its source.
5. Choose **Donor**, click **Report**, then **Get PDF**. Reopen the conversation from the chat history menu.

**What to check** — The report should use 85 attendees and 42 accounts opened. It should leave the estimate of 90 out. The register says nothing about regular account use or changes in income.

## How the review works

- **Before approval**, the assistant can discuss pending notes, compare counts and ask for missing details. Questions and report requests are handled separately from field updates.
- **During review**, the app flags repeated rows, matching participant IDs within a register, and overlapping counts for the same event, measure and month. The reviewer can correct, approve or exclude each source. Excluded records remain visible in chat.
- **After approval**, charts link back to the evidence. Programme, monthly, executive and donor reports use different headings. Monthly reports use the month confirmed during review. Regenerate a report after editing a source. Existing PDFs remain snapshots.

## Where AI helps and where it can fail

Ollama reads field language, extracts counts with supporting quotes, answers questions and drafts the narrative. Python reads recognised spreadsheet columns directly and checks whether extracted counts appear in the quoted text. The app withholds a report section if it detects an unknown citation or a figure missing from its cited sources.

A number can appear in a source and still describe the wrong thing. During testing, an early summary attributed an account count to two sources when only the register mentioned it. I separated earlier questions from source evidence and added citation checks. A reviewer still needs to check what each number means.

## Earlier prototypes

| Approach | What happened in testing | What changed |
|---|---|---|
| Hillpath employment follow-up | A register and dated graduate updates worked for one skills programme. General field notes had no natural place in that workflow. | Made free-text updates and attachments the starting point. |
| Local WhatsApp-style preview | The preview demonstrated the chat flow. It initially rejected notes without a register and later saved some summary requests as evidence. | Separated questions, updates and report requests. |
| Meta WhatsApp Cloud API | The test business account was locked and returned error `131031`. We could not verify two-way delivery. | Tried a sandbox to test the same workflow over WhatsApp. |
| Twilio WhatsApp trial | The backend received four messages. Custom text replies failed with `21654` because the trial required a content template. The PDF also failed to reach the phone. | Moved delivery into the browser so the user could receive free-form replies and download reports directly. |
| First browser chat | It generated reports, but a correction was hard to trace and starting a new chat hid the previous conversation. | Added source review, saved decisions, linked charts and reopenable conversations. |

## Code map

| File | Responsibility |
|---|---|
| [app.py](app.py) | Flask endpoints, Ollama requests, review decisions and SQLite history |
| [attachments.py](attachments.py) | Extract text and spreadsheet rows from uploads |
| [evidence.py](evidence.py) | Check counts, duplicates, conflicts and report citations |
| [report.py](report.py) | Render a one-page A4 PDF with ReportLab |
| [index.html](index.html) | Chat, review panel, charts and downloads |
| [test_chat.py](test_chat.py) | Automated workflow and evidence checks |

## Tests

```sh
.venv/bin/python -m unittest -v
```

The tests use temporary databases and simulated model responses. They cover review decisions, corrections, month filters, citation checks, chat isolation, invalid input and PDF generation. Use the Rampur example above to check the actual model.

## Local storage and limits

- **Inputs** — CSV, XLSX, TXT, DOCX and text-based PDF. Legacy DOC requires macOS `textutil`. Keep requests under 4 MB and source text within 12,000 characters per chat. Scanned pages require transcription.
- **Storage** — Messages, extracted text, decisions and PDFs stay in an unencrypted local SQLite database at `.impact-data/chat.db`. Git ignores it. Clearing the browser cookie loses access to the history. Keep the development server local.
- **Next evaluation** — Test repeated visits across several registers against a manually checked list of participants. Measure missed duplicates and false matches separately before using the tool to estimate unique reach across programmes.

## Vercel deployment

Deploy the repository root as Flask. Connect a dedicated, empty PostgreSQL database through `DATABASE_URL` or `POSTGRES_URL`. Use the pooled SSL connection string. The app creates its tables on first use. Local chat files are excluded from deployment.

Set `OPENROUTER_API_KEY` as a sensitive production variable. Hosted chat uses OpenRouter with a free-only model and a zero price ceiling for input and output tokens. Availability depends on free capacity and the daily request quota. Messages and document extracts go to the hosted model and PostgreSQL. Use synthetic data only. Convert legacy DOC files to DOCX before uploading on Vercel.
